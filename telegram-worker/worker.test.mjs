import test from 'node:test';
import assert from 'node:assert/strict';
import { DatabaseSync } from 'node:sqlite';
import { readFileSync } from 'node:fs';
import worker,{handleUpdate,boundedHistory} from './worker.mjs';
import {keyHash} from '../cloudflare-worker/worker.mjs';

async function fixture() {
    const sql=new DatabaseSync(':memory:');
    sql.exec(readFileSync(new URL('../cloudflare-worker/schema.sql',import.meta.url),'utf8'));
    sql.exec(readFileSync(new URL('./schema.sql',import.meta.url),'utf8'));
    const hash=await keyHash('f'.repeat(43));
    sql.prepare('INSERT INTO clients(hash) VALUES (?)').run(hash);
    const DB={
        prepare(query){return {bind(...args){return {
            async run(){return {success:true,meta:sql.prepare(query).run(...args)};},
            async first(){return sql.prepare(query).get(...args)??null;}
        };}};},
        async batch(items){sql.exec('BEGIN');try{const out=[];for(const item of items) out.push(await item.run());sql.exec('COMMIT');return out;}catch(e){sql.exec('ROLLBACK');throw e;}}
    };
    const calls=[], sent=[];
    const env={DB,TELEGRAM_CLIENT_HASH:hash,AI:{async run(model,options){calls.push(options);return {response:'22'};}},BOT_TOKEN:'fake',WEBHOOK_SECRET:'test'};
    const out={async send(chat,text){sent.push({chat,text});},async typing(){}};
    let id=0;
    async function send(text,uid=11,updateId=++id) {
        return handleUpdate({update_id:updateId,message:{from:{id:uid},chat:{id:uid,type:'private'},text}},env,out);
    }
    return {sql,env,calls,sent,send};
}

test('consent, modes, history and deletion; no model until consent',async()=>{
    const f=await fixture();
    await f.send('/start'); await f.send('17+5?');
    assert.equal(f.calls.length,0);
    assert.equal(f.sql.prepare('SELECT count(*) n FROM tg_users').get().n,0);
    await f.send('/cloud_accept'); await f.send('/teacher'); await f.send('🇹🇯 Тоҷикӣ');
    await f.send('17+5?');
    assert.equal(f.calls.length,1);
    assert.match(f.calls[0].messages[0].content,/Tajik/);
    assert.equal(f.sent.at(-1).text,'22');
    const u=f.sql.prepare('SELECT * FROM tg_users').get();
    assert.equal(u.mode,'Teacher');assert.match(u.history,/17\+5/);
    await f.send('/new');
    assert.equal(f.sql.prepare('SELECT history FROM tg_users').get().history,'[]');
    await f.send('/delete_data');
    assert.equal(f.sql.prepare('SELECT count(*) n FROM tg_users').get().n,0);
});

test('deduplication and user isolation',async()=>{
    const f=await fixture();
    await f.send('/cloud_accept',11,1);await f.send('first',11,2);
    await f.send('first',11,2); assert.equal(f.calls.length,1);
    await f.send('/cloud_accept',12,3);await f.send('second',12,4);
    assert.doesNotMatch(JSON.stringify(f.calls[1]),/first/);
    assert.equal(f.sql.prepare('SELECT day_count FROM server_gate').get().day_count,2);
});

test('no inference on secrets or unsupported documents',async()=>{
    const f=await fixture();await f.send('/cloud_accept');await f.send('password=1234567890');await f.send('/files');
    assert.equal(f.calls.length,0);
});

test('history bounded; prompts containing obvious secret excluded',()=>{
    const items=Array.from({length:16},(_,i)=>({role:i%2?'assistant':'user',content:'a'.repeat(1500)}));
    assert.ok(boundedHistory(items).length<=10);
    assert.deepEqual(boundedHistory([{role:'user',content:'password=1234567890'},{role:'assistant',content:'ok'}]),[]);
});

test('webhook rejects unauthenticated updates before scheduling model',async()=>{
    const f=await fixture();let scheduled=0;
    const ctx={waitUntil(){scheduled++;}};
    const res=await worker.fetch(new Request('https://test/telegram',{method:'POST',body:'{}'}),f.env,ctx);
    assert.equal(res.status,401);assert.equal(scheduled,0);
    const valid=await worker.fetch(new Request('https://test/telegram',{method:'POST',headers:{'X-Telegram-Bot-Api-Secret-Token':'test'},body:'{}'}),f.env,ctx);
    assert.equal(valid.status,200);assert.equal(scheduled,0);
});

test('tasks, quiz, profile, saved answers and progress without model calls',async()=>{
    const f=await fixture();
    await f.send('/cloud_accept');
    await f.send('/goal Learn Python');await f.send('/profile');
    assert.match(f.sent.at(-1).text,/Learn Python/);
    await f.send('🎯 Задачи');await f.send('/answer 9');
    assert.match(f.sent.at(-1).text,/Верно/);
    await f.send('📝 Мини-тест');
    for(const n of [1,3,2,2,3]) await f.send('/quiz_answer '+n);
    assert.match(f.sent.at(-1).text,/5\/5/);
    await f.send('📈 Прогресс');assert.match(f.sent.at(-1).text,/Решено задач: 1/);
    assert.equal(f.calls.length,0);
    await f.send('17+5?');await f.send('/save');await f.send('⭐ Сохранённое');
    assert.match(f.sent.at(-1).text,/22/);
    await f.send('/delete_data');assert.equal(f.sql.prepare('SELECT count(*) n FROM tg_users').get().n,0);
});


test('supported documents are bounded, Unicode parts work, proposals require small Python files',async()=>{
    const {parseFileRequest,readFileSegment}=await import('./files.mjs');
    const raw='а'.repeat(5000);
    const bytes=new TextEncoder().encode(raw);
    const req=parseFileRequest({file_name:'a.py',file_size:bytes.length},'/part 2');
    const part=await readFileSegment(new Response(bytes).body,req);
    assert.equal(part,'а'.repeat(2000));
    assert.throws(()=>parseFileRequest({file_name:'a.exe',file_size:12},''));
    assert.throws(()=>parseFileRequest({file_name:'a.py',file_size:20000001},''));
    assert.throws(()=>parseFileRequest({file_name:'a.py',file_size:8001},'/fix'));
    assert.throws(()=>parseFileRequest({file_name:'a.py',file_size:9000},'/part 101'));
    assert.equal(parseFileRequest({file_name:'a.py',file_size:10},'/fix').fix,true);
});

test('a document is not downloaded before consent and file content is not saved',async()=>{
    const f=await fixture();
    let downloads=0;const messages=[];
    const out={async send(chat,text){messages.push(text)},async typing(){},async file(){downloads++;return new Response('print(2+3)').body;}};
    const event=id=>({update_id:id,message:{from:{id:21},chat:{id:21,type:'private'},document:{file_id:'fake',file_name:'q.py',file_size:10}}});
    await handleUpdate(event(91),f.env,out);
    assert.equal(downloads,0);
    await f.send('/cloud_accept',21,92);
    await handleUpdate(event(93),f.env,out);
    assert.equal(downloads,1);
    assert.match(JSON.stringify(f.calls[0]),/print/);
    assert.equal(f.sql.prepare('SELECT history FROM tg_users WHERE uid=?').get('21').history,'[]');
});

test('authenticated webhook returns direct Telegram menu and cloud model reply', async()=>{
    const f=await fixture();
    const request=async (id,text)=>worker.fetch(new Request('https://test/telegram',{
        method:'POST',headers:{'X-Telegram-Bot-Api-Secret-Token':'test'},
        body:JSON.stringify({update_id:id,message:{from:{id:42},chat:{id:42,type:'private'},text}})
    }),f.env,{});
    const start=await (await request(100,'/start')).json();
    assert.equal(start.method,'sendMessage');
    assert.equal(start.chat_id,42);assert.match(start.text,/IT_AI/);
    assert.ok(start.reply_markup.keyboard.length);
    await request(101,'/cloud_accept');
    const answer=await (await request(102,'17+5?')).json();
    assert.equal(answer.method,'sendMessage');assert.equal(answer.text,'22');
    assert.equal(f.calls.length,1);
    assert.deepEqual(await (await request(102,'17+5?')).json(),{ok:true});
});
