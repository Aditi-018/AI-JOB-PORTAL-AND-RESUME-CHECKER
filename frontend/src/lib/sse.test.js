import { describe, expect, it } from "vitest";
import { parseSSE } from "./sse.js";

/** A ReadableStream that delivers the given byte chunks one read at a time. */
function streamOf(...chunks) {
  return new ReadableStream({
    start(controller) {
      for (const chunk of chunks) controller.enqueue(chunk);
      controller.close();
    },
  });
}

const bytes = (text) => new TextEncoder().encode(text);

async function collect(stream) {
  const events = [];
  for await (const event of parseSSE(stream)) events.push(event);
  return events;
}

describe("parseSSE", () => {
  it("yields one object per data block", async () => {
    const stream = streamOf(bytes('data: {"type":"token","content":"Hi"}\n\ndata: {"type":"done"}\n\n'));

    expect(await collect(stream)).toEqual([{ type: "token", content: "Hi" }, { type: "done" }]);
  });

  it("joins an event that arrives split across network chunks", async () => {
    const stream = streamOf(bytes('data: {"type":"tok'), bytes('en","content":"Hello"}\n'), bytes("\n"));

    expect(await collect(stream)).toEqual([{ type: "token", content: "Hello" }]);
  });

  it("keeps a multi-byte character intact when a chunk boundary cuts through it", async () => {
    const whole = bytes('data: {"type":"token","content":"₹12 LPA"}\n\n');
    const cut = whole.indexOf(0xe2) + 1; // inside the 3-byte rupee sign

    const events = await collect(streamOf(whole.slice(0, cut), whole.slice(cut)));

    expect(events).toEqual([{ type: "token", content: "₹12 LPA" }]);
  });

  it("ignores an unfinished event when the connection drops", async () => {
    const stream = streamOf(bytes('data: {"type":"done"}\n\ndata: {"type":"tok'));

    expect(await collect(stream)).toEqual([{ type: "done" }]);
  });
});
