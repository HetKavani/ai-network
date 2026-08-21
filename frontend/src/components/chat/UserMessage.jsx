import React from 'react';

export default function UserMessage({ text }) {
  return (
    <div className="message-row user">
      <div className="user-bubble">
        {text}
      </div>
    </div>
  );
}
