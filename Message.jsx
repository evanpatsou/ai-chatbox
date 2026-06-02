/** Renders one chat message. Assistant messages stream in token-by-token. */
export default function Message({ role, content, streaming }) {
  const isUser = role === "user";
  return (
    <div className={`msg ${isUser ? "msg--user" : "msg--bot"}`}>
      {!isUser && <div className="msg__avatar" aria-hidden>✦</div>}
      <div className="msg__bubble">
        {content}
        {streaming && <span className="msg__caret" />}
      </div>
    </div>
  );
}
