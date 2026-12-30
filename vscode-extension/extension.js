const vscode = require('vscode');
const path = require('path');
const { explainCode, fixCode } = require('./ollama');

function activate(context) {
    const output = vscode.window.createOutputChannel('IT_AI');
    const previews = new Map();
    let counter = 0;
    let busy = false;

    // Виртуальные документы для предпросмотра. На диск ничего не записывается.
    const provider = vscode.workspace.registerTextDocumentContentProvider('itai-preview', {
        provideTextDocumentContent(uri) {
            return previews.get(uri.toString()) || '';
        }
    });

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

            const answer = await vscode.window.withProgress({
                location: vscode.ProgressLocation.Notification,
                title: fixing ? 'IT_AI предлагает исправление…' : 'IT_AI объясняет выделенный код…',
                cancellable: false
            }, () => fixing
                ? fixCode(code, document.languageId, question)
                : explainCode(code, document.languageId));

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
        vscode.commands.registerCommand('itai.fix', () => run(true))
    );
}

module.exports = { activate };
