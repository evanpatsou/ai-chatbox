/**
 * Streaming client for POST /chat.
 *
 * Sends the full message history and parses the Server-Sent Events stream,
 * invoking callbacks as events arrive:
 *   onToken(text)   - append a chunk to the assistant's reply
 *   onStatus(text)  - show a transient "searching…" indicator
 *   onError(text)   - something went wrong
 *
 * Returns a promise that resolves when the stream is done. Pass an AbortSignal
 * to cancel an in-flight request.
 */
export async function streamChat(messages, { onToken, onStatus, onError, signal }) {
  const res = await fetch("/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ messages }),
    signal,
  });

  if (!res.ok || !res.body) {
    onError?.(`Request failed (${res.status})`);
    return;
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    // SSE frames are separated by a blank line.
    const frames = buffer.split("\n\n");
    buffer = frames.pop() ?? "";

    for (const frame of frames) {
      const line = frame.split("\n").find((l) => l.startsWith("data:"));
      if (!line) continue;
      let evt;
      try {
        evt = JSON.parse(line.slice(5).trim());
      } catch {
        continue;
      }
      if (evt.type === "token") onToken?.(evt.text);
      else if (evt.type === "status") onStatus?.(evt.text);
      else if (evt.type === "error") onError?.(evt.text);
      else if (evt.type === "done") return;
    }
  }
}
