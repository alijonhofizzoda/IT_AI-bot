const test = require('node:test');
const assert = require('node:assert/strict');
const { boundedHistory, validateQuestion } = require('../chat_history');
const { askChatLocal } = require('../ollama');
const { askOnlineChat } = require('../online');
const { chatHtml, createChatCommand } = require('../chat');

test('чат ограничивает вопрос и предыдущие пары', () => {
    assert.equal(validateQuestion('  Что такое Python? '), 'Что такое Python?');
    assert.throws(() => validateQuestion('   '), /вопрос/);
    assert.throws(() => validateQuestion('a'.repeat(1001)), /1000/);
    const history = Array.from({length: 12}, (_, i) => ({
        role: i % 2 ? 'assistant' : 'user', content: String(i) + 'я'.repeat(1400)
    }));
    const result = boundedHistory(history);
    assert.ok(result.length <= 10 && result.length % 2 === 0);
    assert.ok(result.every(item => Array.from(item.content).length <= 1000));
    assert.equal(result[0].role, 'user');
    assert.ok(result.at(-1).content.startsWith('11'));
    assert.ok(Buffer.byteLength(JSON.stringify(result), 'utf8') <= 9000);
    assert.throws(() => boundedHistory([{role:'system',content:'bad'},{role:'assistant',content:'a'}]), /история/);
});

test('локальный чат отправляет только вопрос и ограниченную историю в Ollama', async () => {
    const previous = [{role:'user',content:'Мне нужна помощь'},{role:'assistant',content:'Чем помочь?'}];
    const answer = await askChatLocal('Как работает for?', previous, async (url, options) => {
        assert.equal(url, 'http://127.0.0.1:11434/api/chat');
        assert.equal(options.redirect, 'error');
        const body = JSON.parse(options.body);
        assert.equal(body.model, 'qwen2.5-coder:7b');
        assert.equal(body.messages[0].role, 'system');
        assert.deepEqual(body.messages.slice(1), [...previous, {role:'user',content:'Как работает for?'}]);
        return {ok:true,json:async()=>({message:{content:'Цикл повторяет действия.'}})};
    });
    assert.equal(answer, 'Цикл повторяет действия.');
});

test('онлайн-чат передаёт договорённый формат с ключом только в заголовке', async () => {
    const hello = await askOnlineChat('https://example.test', 'x'.repeat(40), 'Привет', [], async (url, options) => {
        assert.equal(url, 'https://example.test/api/chat');
        assert.equal(options.headers.Authorization, 'Bearer ' + 'x'.repeat(40));
        assert.equal(options.redirect, 'error');
        assert.deepEqual(JSON.parse(options.body), {
            action:'chat',code:'',language:'',question:'Привет',history:[]
        });
        return {ok:true,json:async()=>({answer:'Привет!'})};
    });
    assert.equal(hello, 'Привет!');
    await assert.rejects(askOnlineChat('http://example.test', 'x'.repeat(40), 'Привет', [],
        async()=>assert.fail('Нельзя отправлять на незащищённый адрес')), /HTTPS/);
});

test('разметка чата использует CSP с nonce и вывод текста без HTML', () => {
    const html = chatHtml('abc123');
    assert.match(html, /default-src 'none'/);
    assert.match(html, /script-src 'nonce-abc123'/);
    assert.match(html, /content\.textContent=m\.content/);
    assert.doesNotMatch(html, /innerHTML|unsafe-inline|eval\(/);
});

function setup() {
    let onMessage, dispose, controllerBusy = false, response = 'Отправить';
    const calls = [], states = [], flags = new Map();
    const panel = {
        webview: {
            postMessage(x) { states.push(x); return Promise.resolve(true); },
            onDidReceiveMessage(cb) { onMessage = cb; return { dispose() {} }; }
        },
        onDidDispose(cb) { dispose = cb; return {}; },
        reveal() {}
    };
    const vscode = {
        ViewColumn: {Beside:2},
        window: {
            createWebviewPanel: () => panel,
            showWarningMessage: async (text, options, button) => {
                assert.equal(options.modal,true);
                assert.equal(button,'Отправить');
                calls.push({confirmation:text});
                return response;
            }
        }
    };
    const context = {
        globalState: {get:(key, fallback)=>flags.has(key)?flags.get(key):fallback},
        secrets: {get:async()=> 'k'.repeat(40)}
    };
    const open = createChatCommand(vscode,context,()=>controllerBusy,v=>{controllerBusy=v;},{
        local:async (question, previous) => {
            calls.push({local:question,previous});
            return 'Локальный ответ';
        },
        online:async (address,key,question,previous) => {
            calls.push({online:question,previous,address,key});
            return 'Ответ сервера';
        }
    });
    open();
    return {
        flags, calls, states, open,
        receive: x => onMessage(x),
        setResponse: x => {response=x;},
        dispose: () => dispose(),
        getBusy: () => controllerBusy
    };
}

test('панель сохраняет контекст, очищает его и не использует редактор', async () => {
    const app=setup();
    await app.receive({type:'ready'});
    await app.receive({type:'ask',question:'Первый вопрос'});
    await app.receive({type:'ask',question:'Второй вопрос'});
    assert.deepEqual(app.calls[1].previous, [
        {role:'user',content:'Первый вопрос'}, {role:'assistant',content:'Локальный ответ'}
    ]);
    assert.equal(app.states.at(-1).messages.length,4);
    await app.receive({type:'new'});
    assert.equal(app.states.at(-1).messages.length,0);
    await app.receive({type:'ask',question:'После очистки'});
    assert.deepEqual(app.calls.at(-1).previous,[]);
    assert.equal(app.getBusy(),false);
});

test('смена режима очищает историю, отказ в согласии не отправляет вопрос', async () => {
    const app=setup();
    await app.receive({type:'ask',question:'Локальный приватный текст'});
    app.flags.set('itai.mode','online');
    app.flags.set('itai.server','https://example.test');
    app.setResponse(undefined);
    await app.receive({type:'ask',question:'Не отправить'});
    assert.equal(app.calls.some(c=>c.online),false);
    assert.equal(app.states.at(-1).draft,'Не отправить');
    app.setResponse('Отправить');
    await app.receive({type:'ask',question:'Разрешённый вопрос'});
    assert.equal(app.calls.at(-1).online,'Разрешённый вопрос');
    assert.deepEqual(app.calls.at(-1).previous,[]);
    assert.ok(!JSON.stringify(app.states).includes('k'.repeat(40)));
    app.flags.set('itai.server','https://other.example');
    await app.receive({type:'ask',question:'Новый сервер'});
    assert.deepEqual(app.calls.at(-1).previous,[]);
});
