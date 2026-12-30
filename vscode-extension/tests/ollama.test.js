const test = require('node:test');
const assert = require('node:assert/strict');
const { explainCode, fixCode, selectionSize } = require('../ollama');

test('только выделенный текст отправляется на локальный адрес', async () => {
    let calls = 0;
    const answer = await explainCode('print(2 + 3)', 'python', async (url, options) => {
        calls++;
        assert.equal(url, 'http://127.0.0.1:11434/api/chat');
        const body = JSON.parse(options.body);
        assert.equal(body.model, 'qwen2.5-coder:7b');
        assert.equal(body.stream, false);
        assert.equal(body.messages[1].content, 'Язык кода: python\nОбъясни этот фрагмент:\nprint(2 + 3)');
        return { ok: true, json: async () => ({ message: { content: 'Выводит 5.' } }) };
    });
    assert.equal(answer, 'Выводит 5.');
    assert.equal(calls, 1);
});

test('пустой или слишком большой фрагмент не отправляется', async () => {
    const never = () => assert.fail('запрос не должен выполняться');
    await assert.rejects(explainCode(' ', 'python', never), /8 КБ/);
    await assert.rejects(explainCode('ы'.repeat(4001), 'python', never), /8 КБ/);
});

test('ошибка подключения понятна пользователю', async () => {
    await assert.rejects(explainCode('print(5)', 'python', async () => {
        throw new TypeError('fetch failed');
    }), /Проверь, запущена ли Ollama/);
});

test('пустой ответ обрабатывается', async () => {
    await assert.rejects(explainCode('print(5)', 'python',
        async () => ({ ok: true, json: async () => ({ message: { content: ' ' } }) })
    ), /не вернула ответ/);
});

test('исправление возвращает только предложенный код и сохраняет отступы', async () => {
    const fixed = await fixCode('    return a - b\n', 'python', 'Исправь сложение', async (url, options) => {
        const data = JSON.parse(options.body);
        assert.match(data.messages[1].content, /Исправь сложение/);
        return { ok: true, json: async () => ({ message: { content: '```python\n    return a + b\n```' } }) };
    });
    assert.equal(fixed, '    return a + b\n');
});

test('счётчик считает байты UTF-8 и строки', () => {
    assert.deepEqual(selectionSize('a\nб\n'), { bytes: 5, lines: 2 });
    assert.deepEqual(selectionSize(''), { bytes: 0, lines: 0 });
    assert.equal(selectionSize('ы'.repeat(4001)).bytes, 8002);
});
