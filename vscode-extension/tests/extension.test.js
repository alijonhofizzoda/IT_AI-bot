// Проверка, что редактирование не происходит до подтверждения.
const test = require('node:test');
const assert = require('node:assert/strict');
const Module = require('node:module');

async function scenario(choice, changeDuringPreview = false) {
    const commands = {};
    const edits = [];
    let provider;
    let previewShown = false;
    const document = {
        fileName: 'demo_fix.py', uri: { scheme: 'file' }, languageId: 'python',
        version: 1, isClosed: false, text: 'return a - b',
        getText() { return this.text; }
    };
    const vscode = {
        Range: class {},
        StatusBarAlignment: { Right: 1 },
        ThemeColor: class {},
        Uri: { from: value => ({ ...value, toString: () => value.path + '?' + value.query }) },
        WorkspaceEdit: class { replace(uri, range, fixed) { edits.push(fixed); } },
        ProgressLocation: { Notification: 1 },
        commands: {
            registerCommand(name, callback) { commands[name] = callback; return {}; },
            async executeCommand(name, before, after) {
                assert.equal(name, 'vscode.diff');
                assert.equal(provider.provideTextDocumentContent(before), 'return a - b');
                assert.equal(provider.provideTextDocumentContent(after), 'return a + b');
                assert.equal(edits.length, 0);
                previewShown = true;
            }
        },
        workspace: {
            onDidChangeTextDocument: () => ({}),
            registerTextDocumentContentProvider(scheme, p) { provider = p; return {}; },
            async applyEdit() { return true; }
        },
        window: {
            createStatusBarItem: () => ({ show() {}, hide() {} }),
            onDidChangeTextEditorSelection: () => ({}),
            onDidChangeActiveTextEditor: () => ({}),
            activeTextEditor: { document, selection: { isEmpty: false } },
            createOutputChannel: () => ({}),
            showInputBox: async () => 'Исправь сложение',
            withProgress: async (options, work) => work(),
            async showInformationMessage(text, ...buttons) {
                if (buttons.length) {
                    assert.equal(previewShown, true);
                    assert.equal(edits.length, 0);
                    if (changeDuringPreview) document.version++;
                    return choice;
                }
            },
            showWarningMessage() {},
            showErrorMessage(text) { assert.fail(text); },
            async showTextDocument() {}
        }
    };
    const load = Module._load;
    const oldFetch = global.fetch;
    try {
        Module._load = function(name, ...args) {
            return name === 'vscode' ? vscode : load.call(this, name, ...args);
        };
        delete require.cache[require.resolve('../extension')];
        const { activate } = require('../extension');
        Module._load = load;
        global.fetch = async () => ({ ok: true, json: async () => ({ message: { content: 'return a + b' } }) });
        await activate({ subscriptions: [], globalState: { get: (key, fallback) => fallback } });
        await commands['itai.fix']();
        assert.equal(previewShown, true);
        return edits;
    } finally {
        Module._load = load;
        global.fetch = oldFetch;
    }
}

test('Отмена оставляет файл без изменений', async () => {
    assert.deepEqual(await scenario('Отмена'), []);
});

test('Применить меняет только выделенный фрагмент', async () => {
    assert.deepEqual(await scenario('Применить'), ['return a + b']);
});

test('Изменившийся после предпросмотра файл не перезаписывается', async () => {
    assert.deepEqual(await scenario('Применить', true), []);
});
