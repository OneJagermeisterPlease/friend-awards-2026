import ast
from pathlib import Path


def test_only_login_handlers_can_send_or_edit_messages():
    root = Path(__file__).parents[1] / 'src/awards'
    sends, edits, api_methods = [], [], set()
    for source in root.glob('*.py'):
        tree = ast.parse(source.read_text())
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
                continue
            if node.func.attr != 'call' or not node.args or not isinstance(node.args[0], ast.Constant):
                continue
            method = node.args[0].value
            api_methods.add(method)
            if method == 'sendMessage':
                sends.append(source.name)
            if method == 'editMessageText':
                edits.append(source.name)
    assert sends == ['bot_login.py']
    assert edits == ['bot_confirm.py']
    assert api_methods <= {'getUpdates', 'sendMessage', 'editMessageText', 'answerCallbackQuery'}
    assert not (root / 'bot_notices.py').exists()
    assert not (root / 'bot_delivery.py').exists()
