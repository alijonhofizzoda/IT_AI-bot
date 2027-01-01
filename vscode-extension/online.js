const { validateQuestion, boundedHistory } = require('./chat_history');
const CLOUD_SERVER = 'https://itai-cloud.itai-code-assistant.workers.dev';
// Серверный режим. Код не отправляется, пока пользователь не выберет его.
function serverAddress(value) {
    let url;
    try {
        url = new URL(value);
    } catch {
        throw new Error('Укажи правильный адрес сервера.');
    }
    const loopback = ['127.0.0.1', 'localhost', '[::1]'].includes(url.hostname);
    if (url.username || url.password || url.search || url.hash || url.pathname !== '/' ||
        !(url.protocol === 'https:' || (loopback && url.protocol === 'http:'))) {
        throw new Error('Нужен HTTPS-адрес или локальный http://127.0.0.1.');
    }
    return url.origin;
}

async function askOnline(address, key, action, code, language, question = '', request = fetch) {
    if (!code.trim() || Buffer.byteLength(code, 'utf8') > 8000) {
        throw new Error('Выдели непустой код до 8 КБ.');
    }

    return askServer(address, key, { action, code, language, question }, request);
}

async function askOnlineChat(address, key, question, history = [], request = fetch) {
    return askServer(address, key, { action: 'chat', code: '', language: '',
        question: validateQuestion(question), history: boundedHistory(history) }, request);
}

async function askServer(address, key, payload, request) {
    const base = serverAddress(address);
    if (typeof key !== 'string' || key.length < 32) throw new Error('Настрой ключ сервера.');

    try {
        const response = await request(base + '/api/chat', {
            method: 'POST',
            redirect: 'error',
            signal: AbortSignal.timeout(125000),
            headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + key },
            body: JSON.stringify(payload)
        });
        if (response.status === 401) throw new Error('Неверный ключ сервера IT_AI.');
        if (response.status === 429) throw new Error('Сервер занят. Попробуй позже.');
        if (response.status === 503) throw new Error('На сервере недоступна модель.');
        if (!response.ok) throw new Error('Ошибка сервера HTTP ' + response.status);
        const data = await response.json();
        if (typeof data.answer !== 'string' || !data.answer.trim()) {
            throw new Error('Сервер не вернул ответ.');
        }
        return data.answer;
    } catch (error) {
        if (error.name === 'TimeoutError' || error.name === 'AbortError') {
            throw new Error('Сервер не успел ответить.');
        }
        if (error instanceof TypeError) throw new Error('Не удалось подключиться к серверу IT_AI.');
        throw error;
    }
}

// GET /health не содержит ключа, кода или истории и не запускает модель.
async function checkServer(address, request = fetch) {
    const base = serverAddress(address);
    try {
        const response = await request(base + '/health', {
            method: 'GET', redirect: 'error', signal: AbortSignal.timeout(10000)
        });
        if (!response.ok || (await response.json()).status !== 'ok') {
            throw new Error('Сервер пока недоступен.');
        }
        return true;
    } catch {
        throw new Error('Не удалось проверить сервер IT_AI.');
    }
}

module.exports = { serverAddress, askOnline, askOnlineChat, checkServer, CLOUD_SERVER };
