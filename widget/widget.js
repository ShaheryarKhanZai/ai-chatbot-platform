/**
 * Embeddable chat widget.
 *
 * Drop this on any website:
 *
 *   <script src="https://your-domain.com/widget.js" async></script>
 *   <website-chatbot
 *     api-key="wck_..."
 *     api-url="https://your-domain.com/api/v1"
 *     kb-id="..."
 *   ></website-chatbot>
 *
 * Zero build step, zero framework dependency, isolated in Shadow DOM so it
 * can never collide with the host site's CSS. This is what a company pastes
 * into their site -- it talks to the same /chats and /chats/messages/stream
 * endpoints the admin Playground uses.
 */
(function () {
  "use strict";

  const TEMPLATE = `
    <style>
      :host { all: initial; }
      * { box-sizing: border-box; font-family: -apple-system, "Segoe UI", Roboto, sans-serif; }
      .launcher {
        position: fixed; bottom: 20px; right: 20px; width: 56px; height: 56px;
        border-radius: 50%; background: #5B8CFF; color: white; border: none;
        cursor: pointer; box-shadow: 0 8px 24px rgba(0,0,0,0.25); font-size: 24px;
        display: flex; align-items: center; justify-content: center; z-index: 999999;
        transition: transform 150ms ease;
      }
      .launcher:hover { transform: scale(1.06); }
      .panel {
        position: fixed; bottom: 88px; right: 20px; width: 360px; max-width: calc(100vw - 40px);
        height: 520px; max-height: calc(100vh - 120px); background: #0F1218; border-radius: 14px;
        box-shadow: 0 16px 48px rgba(0,0,0,0.4); display: none; flex-direction: column;
        overflow: hidden; z-index: 999999; border: 1px solid #262B36;
      }
      .panel.open { display: flex; }
      .header {
        padding: 14px 16px; background: #12151B; border-bottom: 1px solid #262B36;
        color: #F4F6FB; font-size: 14px; font-weight: 600; display: flex; justify-content: space-between; align-items: center;
      }
      .close { cursor: pointer; color: #7C86A1; background: none; border: none; font-size: 16px; }
      .messages { flex: 1; overflow-y: auto; padding: 14px; display: flex; flex-direction: column; gap: 10px; }
      .msg { max-width: 85%; padding: 9px 12px; border-radius: 10px; font-size: 13.5px; line-height: 1.5; white-space: pre-wrap; }
      .msg.user { align-self: flex-end; background: #5B8CFF; color: white; }
      .msg.bot { align-self: flex-start; background: #1A1E27; color: #F4F6FB; border: 1px solid #262B36; }
      .cite { display: inline-flex; align-items: center; justify-content: center; min-width: 16px; height: 16px;
        padding: 0 4px; border-radius: 9999px; background: rgba(242,169,59,0.18); color: #F2A93B;
        font-size: 10px; font-weight: 700; margin: 0 1px; cursor: default; }
      .suggestions { display: flex; flex-wrap: wrap; gap: 6px; padding: 0 14px 10px; }
      .chip { font-size: 12px; padding: 5px 10px; border-radius: 999px; background: #1A1E27;
        border: 1px solid #262B36; color: #B9C0D1; cursor: pointer; }
      .chip:hover { border-color: #5B8CFF; color: #F4F6FB; }
      .inputRow { display: flex; gap: 8px; padding: 12px; border-top: 1px solid #262B36; background: #12151B; }
      .inputRow input { flex: 1; background: #1A1E27; border: 1px solid #262B36; border-radius: 8px;
        color: #F4F6FB; padding: 9px 11px; font-size: 13px; outline: none; }
      .inputRow input:focus { border-color: #5B8CFF; }
      .inputRow button { background: #5B8CFF; color: white; border: none; border-radius: 8px;
        padding: 0 14px; font-size: 13px; cursor: pointer; }
      .inputRow button:disabled { opacity: 0.5; cursor: not-allowed; }
      .dot { width: 5px; height: 5px; border-radius: 50%; background: #7C86A1; display: inline-block;
        margin-right: 3px; animation: blink 1.2s infinite; }
      .dot:nth-child(2) { animation-delay: 0.15s; } .dot:nth-child(3) { animation-delay: 0.3s; }
      @keyframes blink { 0%, 100% { opacity: 0.3; } 50% { opacity: 1; } }
    </style>
    <button class="launcher" part="launcher">💬</button>
    <div class="panel" part="panel">
      <div class="header">
        <span>Ask us anything</span>
        <button class="close">✕</button>
      </div>
      <div class="messages"></div>
      <div class="suggestions"></div>
      <div class="inputRow">
        <input type="text" placeholder="Type a message…" />
        <button class="send">Send</button>
      </div>
    </div>
  `;

  const DEFAULT_SUGGESTIONS = ["What can you help with?", "How do I get started?", "Talk to a human"];

  class WebsiteChatbot extends HTMLElement {
    constructor() {
      super();
      this.shadow = this.attachShadow({ mode: "open" });
      this.shadow.innerHTML = TEMPLATE;
      this.chatId = null;
      this.visitorId = this._getOrCreateVisitorId();
    }

    connectedCallback() {
      this.apiKey = this.getAttribute("api-key");
      this.apiUrl = (this.getAttribute("api-url") || "http://localhost:8000/api/v1").replace(/\/$/, "");
      this.kbId = this.getAttribute("kb-id");

      const launcher = this.shadow.querySelector(".launcher");
      const panel = this.shadow.querySelector(".panel");
      const closeBtn = this.shadow.querySelector(".close");
      const input = this.shadow.querySelector(".inputRow input");
      const sendBtn = this.shadow.querySelector(".send");
      const suggestionsEl = this.shadow.querySelector(".suggestions");

      launcher.addEventListener("click", () => {
        panel.classList.toggle("open");
        if (panel.classList.contains("open") && !this.chatId) this._initChat();
      });
      closeBtn.addEventListener("click", () => panel.classList.remove("open"));
      sendBtn.addEventListener("click", () => this._send());
      input.addEventListener("keydown", (e) => {
        if (e.key === "Enter") this._send();
      });

      DEFAULT_SUGGESTIONS.forEach((text) => {
        const chip = document.createElement("button");
        chip.className = "chip";
        chip.textContent = text;
        chip.addEventListener("click", () => {
          input.value = text;
          this._send();
        });
        suggestionsEl.appendChild(chip);
      });
    }

    _getOrCreateVisitorId() {
      const key = "website_chatbot_visitor_id";
      let id = localStorage.getItem(key);
      if (!id) {
        id = "visitor_" + Math.random().toString(36).slice(2, 12);
        localStorage.setItem(key, id);
      }
      return id;
    }

    async _initChat() {
      const res = await fetch(`${this.apiUrl}/chats`, {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-API-Key": this.apiKey },
        body: JSON.stringify({ kb_id: this.kbId, visitor_id: this.visitorId }),
      });
      const data = await res.json();
      this.chatId = data.id;
    }

    _appendMessage(role, text) {
      const messagesEl = this.shadow.querySelector(".messages");
      const el = document.createElement("div");
      el.className = `msg ${role === "user" ? "user" : "bot"}`;
      el.textContent = text;
      messagesEl.appendChild(el);
      messagesEl.scrollTop = messagesEl.scrollHeight;
      return el;
    }

    async _send() {
      const input = this.shadow.querySelector(".inputRow input");
      const sendBtn = this.shadow.querySelector(".send");
      const text = input.value.trim();
      if (!text || !this.chatId) return;
      input.value = "";
      sendBtn.disabled = true;

      this._appendMessage("user", text);
      const botEl = this._appendMessage("bot", "");
      botEl.innerHTML = '<span class="dot"></span><span class="dot"></span><span class="dot"></span>';

      try {
        const res = await fetch(`${this.apiUrl}/chats/messages/stream`, {
          method: "POST",
          headers: { "Content-Type": "application/json", "X-API-Key": this.apiKey },
          body: JSON.stringify({ chat_id: this.chatId, content: text }),
        });
        const reader = res.body.getReader();
        const decoder = new TextDecoder();
        let buffer = "";
        let full = "";
        let citations = [];
        let firstToken = true;

        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          buffer += decoder.decode(value, { stream: true });
          const parts = buffer.split("\n\n");
          buffer = parts.pop() || "";
          for (const part of parts) {
            const match = part.match(/^data: (.*)$/m);
            if (!match) continue;
            const event = JSON.parse(match[1]);
            if (event.type === "token") {
              if (firstToken) {
                botEl.textContent = "";
                firstToken = false;
              }
              full += event.text;
              botEl.textContent = full;
            } else if (event.type === "done") {
              citations = event.citations || [];
              full = event.full_text;
              this._renderWithCitations(botEl, full, citations);
            } else if (event.type === "error") {
              botEl.textContent = event.message;
            }
          }
          this.shadow.querySelector(".messages").scrollTop = 1e9;
        }
      } catch (err) {
        botEl.textContent = "Sorry, something went wrong. Please try again.";
      } finally {
        sendBtn.disabled = false;
      }
    }

    _renderWithCitations(el, text, citations) {
      el.innerHTML = "";
      const parts = text.split(/(\[\d+\])/g);
      parts.forEach((part) => {
        const match = part.match(/^\[(\d+)\]$/);
        if (match && citations[parseInt(match[1], 10) - 1]) {
          const c = citations[parseInt(match[1], 10) - 1];
          const span = document.createElement("span");
          span.className = "cite";
          span.textContent = match[1];
          span.title = `${c.document_title}: ${c.snippet}`;
          el.appendChild(span);
        } else {
          el.appendChild(document.createTextNode(part));
        }
      });
    }
  }

  if (!customElements.get("website-chatbot")) {
    customElements.define("website-chatbot", WebsiteChatbot);
  }
})();
