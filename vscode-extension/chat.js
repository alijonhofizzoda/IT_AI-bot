const { randomBytes } = require('crypto');
const { askChatLocal } = require('./ollama');
const { askOnlineChat, serverAddress } = require('./online');
const { MAX_HISTORY, validateQuestion, boundedHistory } = require('./chat_history');

function chatHtml(nonce) {
    return '<!DOCTYPE html><html lang="ru"><head><meta charset="UTF-8">' +
        '<meta name="viewport" content="width=device-width, initial-scale=1">' +
        '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'nonce-' + nonce +
        '\'; script-src \'nonce-' + nonce + '\';">' +
        '<style nonce="' + nonce + '">' +
        'body{font:var(--vscode-font-size) var(--vscode-font-family);color:var(--vscode-foreground);display:flex;flex-direction:column;height:100vh;box-sizing:border-box;margin:0;padding:16px;gap:12px}' +
        'header,form{display:flex;gap:8px;align-items:center}header{justify-content:space-between}#messages{flex:1;overflow:auto;min-height:40px}' +
        '.bubble{background:var(--vscode-editorWidget-background);border:1px solid var(--vscode-editorWidget-border);padding:10px;margin:8px 0;border-radius:6px}' +
        '.bubble pre{white-space:pre-wrap;overflow-wrap:anywhere;font:inherit;margin:6px 0 0}.user{border-left:3px solid var(--vscode-focusBorder)}' +
        'textarea{flex:1;resize:vertical;min-height:52px;background:var(--vscode-input-background);color:var(--vscode-input-foreground);border:1px solid var(--vscode-input-border);padding:8px;font:inherit}' +
        'button{font:inherit;color:var(--vscode-button-foreground);background:var(--vscode-button-background);border:0;padding:8px 12px;cursor:pointer}button:disabled{opacity:.55;cursor:default}' +
        '#status{min-height:1.4em;color:var(--vscode-descriptionForeground)}.error{color:var(--vscode-errorForeground)!important}small{color:var(--vscode-descriptionForeground)}' +
        '</style></head><body><header><strong>IT_AI — чат</strong><button id="new" type="button">Новый чат</button></header>' +
        '<small>Вопросы о программировании. Чат не читает файлы и не запускает код. Не отправляй пароли, ключи и токены.</small>' +
        '<div id="mode"></div><div id="messages" aria-live="polite"></div><div id="status" role="status"></div>' +
        '<form id="form"><textarea id="question" aria-label="Вопрос" maxlength="1000" placeholder="Напиши вопрос…" required></textarea>' +
        '<button id="send" type="submit">Отправить</button></form>' +
        '<script nonce="' + nonce + '">' +
        'const vscode=acquireVsCodeApi();const messages=document.getElementById("messages");const question=document.getElementById("question");const status=document.getElementById("status");' +
        'const submit=document.getElementById("send");const fresh=document.getElementById("new");let busy=false;let initial=true;' +
        'function bubble(m){const box=document.createElement("div");box.className="bubble "+(m.role==="user"?"user":"assistant");const name=document.createElement("strong");name.textContent=m.role==="user"?"Ты":"IT_AI";const content=document.createElement("pre");content.textContent=m.content;box.append(name,content);messages.appendChild(box);}' +
        'function setBusy(value){busy=value;submit.disabled=value;fresh.disabled=value;question.disabled=value;}' +
        'window.addEventListener("message",({data})=>{if(data.type!=="state")return;messages.replaceChildren();data.messages.forEach(bubble);document.getElementById("mode").textContent=data.mode;' +
        'status.textContent=data.status||"";status.className=data.error?"error":"";setBusy(data.busy);if(typeof data.draft==="string")question.value=data.draft;if(initial&&!data.busy){question.focus();initial=false;}messages.scrollTop=messages.scrollHeight;});' +
        'document.getElementById("form").addEventListener("submit",e=>{e.preventDefault();if(busy)return;const text=question.value.trim();if(!text)return;question.value="";setBusy(true);vscode.postMessage({type:"ask",question:text});});' +
        'question.addEventListener("keydown",e=>{if(e.key==="Enter"&&(e.ctrlKey||e.metaKey)){e.preventDefault();document.getElementById("form").requestSubmit();}});' +
        'fresh.addEventListener("click",()=>{if(!busy){question.value="";vscode.postMessage({type:"new"});}});' +
        'vscode.postMessage({type:"ready"});' +
        '</script></body></html>';
}

function createChatCommand(vscode, context, getBusy, setBusy, clients = {}) {
    const local = clients.local || askChatLocal;
    const online = clients.online || askOnlineChat;
    let panel;

    function configuration() {
        const remote = context.globalState.get('itai.mode', 'local') === 'online';
        const address = remote ? serverAddress(context.globalState.get('itai.server')) : '';
        return { remote, address, identity: remote ? address : 'local' };
    }

    return function openChat() {
        if (panel) {
            panel.reveal(vscode.ViewColumn.Beside);
            return;
        }
        const view = vscode.window.createWebviewPanel('itai-chat', 'IT_AI: Чат',
            vscode.ViewColumn.Beside, { enableScripts: true, localResourceRoots: [] });
        panel = view;
        let history = [];
        let identity;
        let pending = '';
        let waiting = false;
        let disposed = false;
        let status = '';
        let error = false;

        function modeLabel() {
            try {
                const config = configuration();
                return config.remote ? 'Сервер: ' + config.address : 'Локальная Ollama';
            } catch {
                return 'Настрой сервер IT_AI или выбери локальный режим.';
            }
        }

        function sendState(draft) {
            if (disposed) return;
            const messages = history.slice();
            if (pending) messages.push({ role: 'user', content: pending });
            void view.webview.postMessage({
                type: 'state', messages, busy: waiting, status, error, mode: modeLabel(),
                ...(typeof draft === 'string' ? { draft } : {})
            });
        }

        const subscription = view.webview.onDidReceiveMessage(async message => {
            if (!message || disposed) return;
            if (message.type === 'ready') { sendState(); return; }
            if (message.type === 'new') {
                if (waiting) return;
                history = []; identity = undefined; status = ''; error = false;
                sendState('');
                return;
            }
            if (message.type !== 'ask' || waiting) return;

            let question;
            let config;
            try {
                question = validateQuestion(message.question);
                if (getBusy()) throw new Error('IT_AI уже готовит ответ. Попробуй позже.');
                config = configuration();
            } catch (err) {
                status = err.message; error = true;
                sendState(typeof message.question === 'string' ? message.question : '');
                return;
            }

            // Never carry old messages to a different server or mode.
            if (identity !== config.identity) history = [];
            identity = config.identity;
            waiting = true; setBusy(true); pending = question; error = false;
            status = config.remote ? 'Ожидаю подтверждение отправки…' : 'IT_AI думает…';
            sendState();
            let draft;
            try {
                const previous = boundedHistory(history);
                let answer;
                if (config.remote) {
                    const key = await context.secrets.get('itai.apiKey');
                    if (typeof key !== 'string' || key.length < 32) {
                        throw new Error('Сначала настрой онлайн-режим IT_AI.');
                    }
                    const choice = await vscode.window.showWarningMessage(
                        'Отправить этот вопрос и до 10 предыдущих сообщений на ' + config.address +
                        '? Файлы не читаются. Отправляй только текст без секретов.',
                        { modal: true }, 'Отправить');
                    if (choice !== 'Отправить' || disposed) {
                        status = 'Не отправлено.';
                        draft = question;
                        return;
                    }
                    status = 'Сервер IT_AI думает…'; sendState();
                    answer = await online(config.address, key, question, previous);
                } else {
                    answer = await local(question, previous);
                }
                if (!disposed) {
                    history = history.concat({ role: 'user', content: question },
                        { role: 'assistant', content: answer }).slice(-MAX_HISTORY);
                    status = 'Готово.';
                }
            } catch (err) {
                status = 'IT_AI: ' + err.message; error = true; draft = question;
            } finally {
                pending = ''; waiting = false; setBusy(false);
                sendState(draft);
            }
        });
        view.onDidDispose(() => {
            disposed = true; history = []; pending = ''; subscription.dispose();
            if (panel === view) panel = undefined;
        });
        view.webview.html = chatHtml(randomBytes(16).toString('hex'));
    };
}

module.exports = { chatHtml, createChatCommand };
