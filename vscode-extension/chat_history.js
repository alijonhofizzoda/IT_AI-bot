const MAX_QUESTION = 1000;
const MAX_HISTORY = 10;
const MAX_HISTORY_JSON = 9000;

function validateQuestion(question) {
    if (typeof question !== 'string' || !question.trim()) {
        throw new Error('Напиши вопрос.');
    }
    const text = question.trim();
    if (Array.from(text).length > MAX_QUESTION) {
        throw new Error('Вопрос должен быть не длиннее 1000 символов.');
    }
    return text;
}

// Store at most five completed question/answer pairs in model context.
function boundedHistory(history = []) {
    if (!Array.isArray(history) || history.length % 2 !== 0) throw new Error('Неверная история чата.');
    const tail = history.slice(-MAX_HISTORY).map((message, index) => {
        const role = index % 2 === 0 ? 'user' : 'assistant';
        if (!message || message.role !== role || typeof message.content !== 'string' || !message.content.trim()) {
            throw new Error('Неверная история чата.');
        }
        return { role, content: Array.from(message.content.trim()).slice(0, MAX_QUESTION).join('') };
    });
    while (Buffer.byteLength(JSON.stringify(tail), 'utf8') > MAX_HISTORY_JSON) {
        tail.splice(0, 2);
    }
    return tail;
}

module.exports = { MAX_HISTORY, validateQuestion, boundedHistory };
