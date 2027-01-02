// Read only a user-selected portion of a supported text upload.
export const MAX_FILE=20_000_000;
export const SMALL_FILE=8000;
export const PART_CHARS=2000;
const supported=['py','js','html','css','sql','txt'];

export function parseFileRequest(doc,caption='') {
    const ext=(doc.file_name||'').split('.').at(-1).toLowerCase();
    if (!supported.includes(ext)) throw new Error('Поддерживаемые файлы: .py .js .html .css .sql .txt');
    if (!Number.isSafeInteger(doc.file_size)||doc.file_size<1||doc.file_size>MAX_FILE) throw new Error('Файл должен быть не больше 20 МБ.');
    const fix=caption.trim().split(/\s+/)[0]==='/fix';
    const match=caption.trim().match(/^\/part\s+(\d+)(?:\s+([\s\S]*))?$/);
    if (caption.trim().startsWith('/part')&&!match) throw new Error('Укажи часть: /part 2');
    const part=match?Number(match[1]):1;
    if (!Number.isSafeInteger(part)||part<1||part>100) throw new Error('В облачном пилоте доступны части 1–100. Дальние части — в локальном IT_AI.');
    if (doc.file_size<=SMALL_FILE&&part!==1) throw new Error('Небольшой файл анализируется целиком.');
    if (fix&&(ext!=='py'||doc.file_size>SMALL_FILE)) throw new Error('Исправление: только Python до 8 КБ.');
    const question=(match ? (match[2]||'') : caption.replace(/^\/fix\s*/, '')).trim().slice(0,500);
    return {ext,fix,part,question,size:doc.file_size};
}

export async function readFileSegment(stream,request) {
    const reader=stream.getReader();
    const decoder=new TextDecoder('utf-8',{fatal:true});
    let bytes=0,seen=0,text='';
    const from=(request.part-1)*PART_CHARS;
    const full=request.size<=SMALL_FILE;
    try {
        while(true) {
            const {done,value}=await reader.read();
            if(done) {
                const tail=decoder.decode();
                if(full) text+=tail;
                break;
            }
            bytes+=value.byteLength;
            if(bytes>MAX_FILE||bytes>request.size||full&&bytes>SMALL_FILE) throw new Error('Файл слишком большой.');
            const chars=decoder.decode(value,{stream:true});
            if(full) text+=chars;
            else {
                // Count Unicode code points, not bytes or surrogate pairs.
                for (const char of chars) {
                    if(seen>=from&&text.length<PART_CHARS*2) text+=char;
                    seen++;
                    if(seen>=from+PART_CHARS){await reader.cancel();return text;}
                }
            }
        }
        if (!text.trim()) throw new Error('Часть пуста или файл не текстовый.');
        return text;
    } finally {reader.releaseLock();}
}
