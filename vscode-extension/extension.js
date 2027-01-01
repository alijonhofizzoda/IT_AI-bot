const vscode = require('vscode');
const path = require('path');
const { explainCode, fixCode, selectionSize, cleanFixedCode } = require('./ollama');
const { serverAddress, askOnline, checkServer, CLOUD_SERVER } = require('./online');
const { createChatCommand } = require('./chat');

async function activate(context) {
    const output = vscode.window.createOutputChannel('IT_AI');
    const previews = new Map();
    let counter = 0;
    let busy = false;

    // Размер выделения виден ещё до отправки запроса.
    const status = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Right, 100);
    status.tooltip = 'IT_AI: лимит 8000 байт (8 КБ) на одно выделение. Число строк зависит от длины текста.';
    function updateSize() {
        const editor = vscode.window.activeTextEditor;
        if (!editor || !['file', 'untitled'].includes(editor.document.uri.scheme)) {
            status.hide();
            return;
        }
        const code = editor.selection.isEmpty ? '' : editor.document.getText(editor.selection);
        const size = selectionSize(code);
        status.text = 'IT_AI [' + (context.globalState.get('itai.mode', 'local') === 'online' ? 'online' : 'local') + ']: ' + size.bytes + ' / 8000 Б · ' + size.lines + ' стр.';
        status.backgroundColor = size.bytes > 8000
            ? new vscode.ThemeColor('statusBarItem.errorBackground') : undefined;
        status.show();
    }
    context.subscriptions.push(
        status,
        vscode.window.onDidChangeTextEditorSelection(updateSize),
        vscode.window.onDidChangeActiveTextEditor(updateSize),
        vscode.workspace.onDidChangeTextDocument(updateSize)
    );
    updateSize();

    // Виртуальные документы для предпросмотра. На диск ничего не записывается.
    const provider = vscode.workspace.registerTextDocumentContentProvider('itai-preview', {
        provideTextDocumentContent(uri) {
            return previews.get(uri.toString()) || '';
        }
    });

    // Настройки сервера хранятся у пользователя, не в коде проекта.
    async function configureOnline(defaultAddress) {
        const address = await vscode.window.showInputBox({
            prompt: 'Адрес сервера IT_AI',
            value: defaultAddress || context.globalState.get('itai.server', CLOUD_SERVER)
        });
        if (address === undefined) return;
        try {
            const server = serverAddress(address);
            const key = await vscode.window.showInputBox({
                prompt: 'Введи ключ сервера IT_AI (не токен Telegram)',
                password: true,
                ignoreFocusOut: true
            });
            if (key === undefined) return;
            if (!/^[A-Za-z0-9_-]{32,}$/.test(key.trim())) throw new Error('Проверь формат ключа IT_AI.');
            const choice = await vscode.window.showWarningMessage(
                'В онлайн-режиме данные будут отправляться на ' + server + '. Подключить сервер?',
                { modal: true }, 'Подключить');
            if (choice !== 'Подключить') return;
            await context.secrets.store('itai.apiKey', key.trim());
            await context.globalState.update('itai.server', server);
            await context.globalState.update('itai.mode', 'online');
            updateSize();
            vscode.window.showInformationMessage('IT_AI: включён серверный режим.');
        } catch (error) {
            vscode.window.showErrorMessage('IT_AI: ' + error.message);
        }
    }

    async function useLocal() {
        await context.globalState.update('itai.mode', 'local');
        updateSize();
        vscode.window.showInformationMessage('IT_AI: включён локальный режим.');
    }

    // Простая настройка первого запуска без автоматической передачи кода.
    async function setup() {
        const option = await vscode.window.showQuickPick([
            { label: 'Облако IT_AI', description: 'Без Ollama, нужен индивидуальный ключ', mode: 'cloud' },
            { label: 'Свой сервер', description: 'Указать HTTPS-адрес и ключ', mode: 'server' },
            { label: 'Локальная Ollama', description: 'Работа на своём компьютере', mode: 'local' }
        ], { placeHolder: 'Как ты хочешь использовать IT_AI?' });
        if (!option) return;
        if (option.mode === 'local') return useLocal();
        await configureOnline(option.mode === 'cloud' ? CLOUD_SERVER : undefined);
    }

    async function testConnection() {
        if (context.globalState.get('itai.mode', 'local') !== 'online') {
            vscode.window.showInformationMessage('IT_AI: локальный режим. Для облака выбери «Начать работу».');
            return;
        }
        const address = context.globalState.get('itai.server');
        try {
            await checkServer(address);
            vscode.window.showInformationMessage('IT_AI: сервер доступен. Ключ и квота проверяются при первом запросе.');
        } catch (error) {
            vscode.window.showErrorMessage('IT_AI: ' + error.message);
        }
    }

    // Одноразовая настройка тестового сервера владельцем этого компьютера.
    async function pairLocalServer() {
        if (!process.env.LOCALAPPDATA || !context.secrets) return;
        const fs = require('fs').promises;
        const file = path.join(process.env.LOCALAPPDATA, 'IT_AI', 'pair.env');
        try {
            const text = await fs.readFile(file, 'utf8');
            const match = text.trim().match(/^ITAI_API_KEY=([A-Za-z0-9_-]{32,})$/);
            if (!match) throw new Error('Некорректный файл настройки IT_AI.');
            await context.secrets.store('itai.apiKey', match[1]);
            await context.globalState.update('itai.server', 'http://127.0.0.1:8765');
            await context.globalState.update('itai.mode', 'online');
            await fs.unlink(file);
            updateSize();
            vscode.window.showInformationMessage('IT_AI: локальный тестовый сервер подключён.');
        } catch (error) {
            if (error.code !== 'ENOENT') {
                vscode.window.showErrorMessage('IT_AI: не удалось закончить локальную настройку.');
            }
        }
    }

    function getSelection() {
        const editor = vscode.window.activeTextEditor;
        if (!editor || editor.selection.isEmpty) {
            vscode.window.showWarningMessage('IT_AI: сначала выдели код.');
            return;
        }

        const document = editor.document;
        const name = path.basename(document.fileName).toLowerCase();
        if (!['file', 'untitled'].includes(document.uri.scheme) || name.startsWith('.') ||
            /config|secret|credential|password|token|settings/.test(name)) {
            vscode.window.showWarningMessage('IT_AI: выбери обычный файл без секретов.');
            return;
        }
        const range = new vscode.Range(editor.selection.start, editor.selection.end);
        const code = document.getText(range);
        if (!code.trim() || Buffer.byteLength(code, 'utf8') > 8000) {
            vscode.window.showWarningMessage('IT_AI: выдели непустой фрагмент до 8 КБ.');
            return;
        }
        return { document, range, code, version: document.version };
    }

    async function previewAndApply(selection, fixed) {
        const { document, range, code, version } = selection;
        if (fixed === code) {
            vscode.window.showInformationMessage('IT_AI: изменений нет.');
            return;
        }

        const extension = path.extname(document.fileName) || '.txt';
        const id = String(++counter);
        const before = vscode.Uri.from({ scheme: 'itai-preview', path: '/before' + extension, query: id });
        const after = vscode.Uri.from({ scheme: 'itai-preview', path: '/after' + extension, query: id });
        previews.clear();
        previews.set(before.toString(), code);
        previews.set(after.toString(), fixed);
        await vscode.commands.executeCommand('vscode.diff', before, after, 'IT_AI: до → после');

        // Изменения применяются только после явного подтверждения.
        const choice = await vscode.window.showInformationMessage(
            'IT_AI: проверь изменения. Применить выделенный фрагмент?', 'Применить', 'Отмена');
        if (choice !== 'Применить') {
            vscode.window.showInformationMessage('IT_AI: отменено, файл не изменён.');
            return;
        }

        if (document.isClosed || document.version !== version || document.getText(range) !== code) {
            vscode.window.showWarningMessage('IT_AI: исходный код изменился. Повтори запрос.');
            return;
        }
        const edit = new vscode.WorkspaceEdit();
        edit.replace(document.uri, range, fixed);
        const applied = await vscode.workspace.applyEdit(edit);
        if (applied) {
            await vscode.window.showTextDocument(document);
            vscode.window.showInformationMessage('IT_AI: изменения применены. Проверь код и сохрани Ctrl+S.');
        } else {
            vscode.window.showErrorMessage('IT_AI: не удалось применить изменения.');
        }
    }

    async function run(fixing) {
        if (busy) {
            vscode.window.showInformationMessage('IT_AI уже готовит ответ.');
            return;
        }
        const selection = getSelection();
        if (!selection) return;
        busy = true;
        try {
            const { code, document } = selection;
            let question;
            if (fixing) {
                question = await vscode.window.showInputBox({
                    prompt: 'Что исправить в выделенном коде?',
                    value: 'Исправь ошибки'
                });
                if (question === undefined) return;
            }

            const online = context.globalState.get('itai.mode', 'local') === 'online';
            const address = context.globalState.get('itai.server');
            const key = online ? await context.secrets.get('itai.apiKey') : undefined;
            if (online) {
                const server = serverAddress(address);
                const choice = await vscode.window.showWarningMessage(
                    'Отправить выделенный код и вопрос на ' + server + '? Не отправляй секреты.',
                    { modal: true }, 'Отправить');
                if (choice !== 'Отправить') return;
            }
            const answer = await vscode.window.withProgress({
                location: vscode.ProgressLocation.Notification,
                title: online ? 'IT_AI: сервер готовит ответ…'
                    : fixing ? 'IT_AI предлагает исправление…' : 'IT_AI объясняет выделенный код…',
                cancellable: false
            }, async () => {
                if (online) {
                    const result = await askOnline(address, key, fixing ? 'fix' : 'explain',
                        code, document.languageId, question || '');
                    return fixing ? cleanFixedCode(result, code) : result.trim();
                }
                return fixing ? fixCode(code, document.languageId, question)
                    : explainCode(code, document.languageId);
            });

            if (fixing) {
                await previewAndApply(selection, answer);
            } else {
                output.clear();
                output.appendLine('IT_AI — объяснение кода:');
                output.appendLine(answer);
                output.show();
            }
        } catch (error) {
            vscode.window.showErrorMessage('IT_AI: ' + error.message);
        } finally {
            busy = false;
        }
    }

    context.subscriptions.push(
        output, provider,
        vscode.commands.registerCommand('itai.explain', () => run(false)),
        vscode.commands.registerCommand('itai.fix', () => run(true)),
        vscode.commands.registerCommand('itai.online', () => configureOnline()),
        vscode.commands.registerCommand('itai.setup', setup),
        vscode.commands.registerCommand('itai.checkConnection', testConnection),
        vscode.commands.registerCommand('itai.local', useLocal),
        vscode.commands.registerCommand('itai.chat', createChatCommand(vscode, context, () => busy, value => { busy = value; }))
    );
    await pairLocalServer();
    if (context.secrets && !context.globalState.get('itai.welcomeShown', false)) {
        await context.globalState.update('itai.welcomeShown', true);
        if (!context.globalState.get('itai.mode')) {
            const choice = await vscode.window.showInformationMessage('Добро пожаловать в IT_AI!', 'Начать работу', 'Позже');
            if (choice === 'Начать работу') await setup();
        }
    }
}

module.exports = { activate };
