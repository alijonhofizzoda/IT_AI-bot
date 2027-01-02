// Verified exercises, profile and saved answers, without AI requests.
import bank from '../data/tasks.json' with { type: 'json' };

const levels = ['beginner','intermediate','advanced'];
const languageNames = {'beginner':'Начинающий','intermediate':'Средний','advanced':'Продвинутый'};
const buttons = {'🎯 Задачи':'/task','📝 Мини-тест':'/quiz','📈 Прогресс':'/progress','⭐ Сохранённое':'/saved','👤 Профиль':'/profile','⚙️ Настройки':'/settings'};

function parse(value, fallback) {
    try { return JSON.parse(value)??fallback; } catch { return fallback; }
}

export async function learningCommand({text,cmd,state,uid,chat,db,out,menu,hasSecret}) {
    cmd=buttons[text]||cmd;
    const parts=text.split(/\s+/);
    const topic=text.startsWith('/')?(parts[1]?.toLowerCase()||'python'):'python';
    const value=text.slice(parts[0].length).trim();
    const send=(message,keyboard=menu)=>out.send(chat,message,keyboard);
    if (cmd==='/profile') {
        await send(`👤 Профиль\nУровень: ${languageNames[state.level]}\nЯзык: ${state.programming_language}\nЦель: ${state.goal||'Не указана'}\n/level beginner|intermediate|advanced\n/learn Python\n/goal Твоя цель`);
        return true;
    }
    if (cmd==='/level'||cmd==='/learn'||cmd==='/goal') {
        const field={'/level':'level','/learn':'programming_language','/goal':'goal'}[cmd];
        const allowed=value&&(cmd==='/level'?levels.includes(value):value.length<=(cmd==='/learn'?40:200)&&!hasSecret(value));
        if (!allowed) {await send('Проверь значение. /profile — инструкция.');return true;}
        // Field names come only from the fixed map above.
        await db.prepare('UPDATE tg_users SET '+field+'=? WHERE uid=?').bind(value,uid).run();
        await send('Сохранено.'); return true;
    }
    if (cmd==='/task') {
        const level=text.startsWith('/')?(parts[2]||state.level):state.level;
        const choices=bank.tasks.filter(x=>x.topic===topic&&x.level===level);
        if (!choices.length) {await send('Темы: python, oop, sql. Пример: /task python beginner');return true;}
        const task=choices[0];
        await db.prepare('UPDATE tg_users SET task_id=? WHERE uid=?').bind(task.id,uid).run();
        await send('🎯 '+task.question+'\nОтветь /answer ТВОЙ_ОТВЕТ');return true;
    }
    if (cmd==='/answer') {
        const task=bank.tasks.find(x=>x.id===state.task_id);
        if (!task||!value) {await send('Сначала /task, затем /answer');return true;}
        const correct=value.toLowerCase()===task.answer.toLowerCase();
        const solved=parse(state.solved,[]);
        if (correct&&!solved.includes(task.id)) solved.push(task.id);
        await db.prepare('UPDATE tg_users SET attempts=attempts+1,solved=?,task_id=? WHERE uid=? AND task_id=?')
            .bind(JSON.stringify(solved),correct?null:task.id,uid,task.id).run();
        await send(correct?'✅ Верно!':'Пока неверно, попробуй ещё раз.'); return true;
    }
    function questionKeyboard(t,index) {
        const q=bank.quiz[t][index];
        return {keyboard:q.options.map((option,i)=>[`Вопрос ${index+1}: ${i+1}. ${option}`]),resize_keyboard:true};
    }
    async function question(t,index) {
        await send(`📝 ${index+1}/5. ${bank.quiz[t][index].q}`,questionKeyboard(t,index));
    }
    if (cmd==='/quiz') {
        if (!Object.hasOwn(bank.quiz,topic)) {await send('Выбери /quiz python, /quiz oop или /quiz sql');return true;}
        await db.prepare('UPDATE tg_users SET quiz_topic=?,quiz_index=0,quiz_score=0 WHERE uid=?').bind(topic,uid).run();
        await question(topic,0);return true;
    }
    if (text.startsWith('Вопрос ')||cmd==='/quiz_answer') {
        const t=state.quiz_topic,i=state.quiz_index;
        if (!t||!bank.quiz[t]?.[i]) {await send('Начни /quiz');return true;}
        const q=bank.quiz[t][i];
        const generated=q.options.map((o,n)=>`Вопрос ${i+1}: ${n+1}. ${o}`);
        const selected=cmd==='/quiz_answer'?Number(parts[1])-1:generated.indexOf(text);
        if (!Number.isInteger(selected)||selected<0||selected>3) {await send('Выбери ответ текущего вопроса.',questionKeyboard(t,i));return true;}
        const right=selected===q.correct;
        const score=state.quiz_score+Number(right);
        const done=i===4;
        const changed=await db.prepare('UPDATE tg_users SET quiz_topic=?,quiz_index=?,quiz_score=?,quiz_correct=quiz_correct+?,quiz_total=quiz_total+? WHERE uid=? AND quiz_topic=? AND quiz_index=?')
            .bind(done?null:t,i+1,score,done?score:0,done?5:0,uid,t,i).run();
        if (changed.meta.changes!==1) return true;
        await send((right?'✅ Верно. ':'❌ Неверно. ')+q.explain);
        if (done) await send(`📊 Результат: ${score}/5. /progress — прогресс.`);
        else await question(t,i+1);
        return true;
    }
    if (cmd==='/progress') {
        await send(`📈 Прогресс\nРешено задач: ${parse(state.solved,[]).length}\nПопыток: ${state.attempts}\nМини-тесты: ${state.quiz_correct}/${state.quiz_total}`);
        return true;
    }
    if (cmd==='/save') {
        const history=parse(state.history,[]);
        const last=history.at(-1);
        if (!last||last.role!=='assistant'||hasSecret(last.content)) {await send('Нет ответа для сохранения.');return true;}
        const saved=parse(state.saved,[]);
        if (!saved.includes(last.content)) saved.push(last.content);
        await db.prepare('UPDATE tg_users SET saved=? WHERE uid=?').bind(JSON.stringify(saved.slice(-10)),uid).run();
        await send('⭐ Последний ответ сохранён.');return true;
    }
    if (cmd==='/saved') {
        const saved=parse(state.saved,[]);
        if (!saved.length) await send('Нет сохранённых ответов. /save — сохранить последний ответ ИИ.');
        else for (let i=0;i<saved.length;i++) await send(`${i+1}. ${saved[i]}`);
        return true;
    }
    if (cmd==='/settings') {
        await send('⚙️ Настройки\n/language — язык\n/profile — профиль\n/new — новый диалог\n/cloud_info — данные\n/delete_data — удалить данные\n/save — сохранить ответ ИИ.');
        return true;
    }
    return false;
}
