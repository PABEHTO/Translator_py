import re
from typing import List, Tuple, Optional

token_specification = [
    ('PREPROCESSOR',   r'#\s*[a-zA-Z_][a-zA-Z0-9_]*.*'),
    ('COMMENT_MULTI',  r'/\*[\s\S]*?\*/'),
    ('COMMENT_SINGLE', r'//.*'),
    ('STRING',         r'"([^"\\]|\\.)*"'),
    ('CHAR',           r"'([^'\\]|\\.)*'"),
    ('KEYWORD',        r'\b(?:auto|bool|break|case|catch|char|class|const|constexpr|continue|default|delete|do|double|else|enum|explicit|export|extern|false|float|for|friend|goto|if|inline|int|long|mutable|namespace|new|noexcept|nullptr|operator|private|protected|public|register|reinterpret_cast|return|short|signed|sizeof|static|static_assert|static_cast|struct|switch|template|this|throw|true|try|typedef|typeid|typename|union|unsigned|using|virtual|void|volatile|while|wchar_t)\b'),
    ('IDENTIFIER',     r'\b[A-Za-z_][A-Za-z0-9_]*\b'),
    ('SCOPE',          r'::'),
    ('ARROW',          r'->'),
    ('OPERATOR',       r'\+\+|--|==|!=|<=|>=|<<=|>>=|&&|\|\||\+=|-=|\*=|/=|%=|&=|\|=|\^=|~|!|&|\||\^|\+|-|\*|/|%|<|>|=|\?|:'),
    ('NUMBER',         r'\b\d+(?:\.\d+)?(?:[eE][+-]?\d+)?[uUlLfF]?\b'),
    ('DOT',            r'\.'),
    ('DELIMITER',      r'[()\[\]{};,]'),
    ('SKIP',           r'[ \t]+'),
    ('NEWLINE',        r'\n'),
    ('MISMATCH',       r'.'),
]

token_regex = re.compile(
    '|'.join(f'(?P<{name}>{pattern})' for name, pattern in token_specification)
)

def tokenize(code: str) -> List[Tuple[str, str]]:
    tokens: List[Tuple[str,str]] = []
    for mo in token_regex.finditer(code):
        kind, val = mo.lastgroup, mo.group()
        if kind in ('SKIP', 'NEWLINE', 'COMMENT_SINGLE', 'COMMENT_MULTI'):
            continue
        if kind == 'MISMATCH':
            raise RuntimeError(f"Unexpected character {val!r}")
        tokens.append((kind, val))
    tokens.append(('EOF',''))
    return tokens

class Node: pass

class Program(Node):
    def __init__(self, funcs: List['Function']):
        self.funcs = funcs

class Function(Node):
    def __init__(self, ret_type: str, name: str, body: 'Block'):
        self.ret_type = ret_type
        self.name     = name
        self.body     = body

class Block(Node):
    def __init__(self, stmts: List[Node]):
        self.stmts = stmts

class VarDecl(Node):
    def __init__(self, var_type: str, name: str, init: Optional['Expr']):
        self.var_type = var_type
        self.name     = name
        self.init     = init

class IfStmt(Node):
    def __init__(self, cond: 'Expr', then_branch: Node, else_branch: Optional[Node]):
        self.cond        = cond
        self.then_branch = then_branch
        self.else_branch = else_branch

class ReturnStmt(Node):
    def __init__(self, expr: Optional['Expr']):
        self.expr = expr

class ExprStmt(Node):
    def __init__(self, expr: 'Expr'):
        self.expr = expr

class Expr(Node): pass
class BinaryOp(Expr):
    def __init__(self, op: str, left: Expr, right: Expr):
        self.op    = op
        self.left  = left
        self.right = right

class UnaryOp(Expr):
    def __init__(self, op: str, expr: Expr):
        self.op   = op
        self.expr = expr

class Literal(Expr):
    def __init__(self, value: str):
        self.value = value

class Identifier(Expr):
    def __init__(self, name: str):
        self.name = name

# HERE

class BreakStmt(Node): pass
class ContinueStmt(Node): pass
class DeleteStmt(Node):
    def __init__(self, expr: Expr):
        self.expr = expr

class WhileStmt(Node):
    def __init__(self, cond: Expr, body: Node):
        self.cond = cond
        self.body = body

class DoWhileStmt(Node):
    def __init__(self, body: Node, cond: Expr):
        self.body = body
        self.cond = cond

class ForStmt(Node):
    def __init__(self, init: Optional[Node], cond: Optional[Expr], update: Optional[Expr], body: Node):
        self.init = init
        self.cond = cond
        self.update = update
        self.body = body

class CharLiteral(Expr):
    def __init__(self, value: str):
        self.value = value

class StringLiteral(Expr):
    def __init__(self, value: str):
        self.value = value

class MemberAccess(Expr):
    def __init__(self, base: Expr, member: str):
        self.base = base
        self.member = member

class PointerAccess(Expr):
    def __init__(self, base: Expr, member: str):
        self.base = base
        self.member = member

class ArrayAccess(Expr):
    def __init__(self, base: Expr, index: Expr):
        self.base = base
        self.index = index

class FuncCall(Expr):
    def __init__(self, func: Expr, args: List[Expr]):
        self.func = func
        self.args = args

class Parser:
    def __init__(self, tokens: List[Tuple[str, str]]):
        self.tokens = tokens
        self.pos = 0
        self.type_keywords = {'int', 'float', 'char', 'bool', 'void', 'double'}
        self.type_modifiers = {'const', 'unsigned', 'signed', 'long', 'short', 'static', 'extern', 'mutable', 'volatile'}

    def peek(self) -> Tuple[str,str]:
        return self.tokens[self.pos]

    def advance(self) -> Tuple[str,str]:
        tok = self.peek()
        self.pos += 1
        return tok

    def expect(self, kind: str, val: Optional[str] = None) -> Tuple[str,str]:
        k,v = self.peek()
        if k != kind or (val is not None and v != val):
            raise RuntimeError(f"Expected {kind} {val}, got {k} {v}")
        return self.advance()

    def parse(self) -> Program:
        funcs = []
        while True:
            k,_ = self.peek()
            if k == 'EOF':
                break
            if k == 'PREPROCESSOR':
                self.advance()
                continue
            funcs.append(self.parse_function())
        return Program(funcs)

##New one{
    def parse_function(self) -> Function:
        ret_type = self.parse_type()
        _, name = self.expect('IDENTIFIER')
        self.expect('DELIMITER', '(')

        args = []
        if self.peek()[1] != ')':
            while True:
                arg_type = self.parse_type()
                _, arg_name = self.expect('IDENTIFIER')
                args.append((arg_type, arg_name))
                if self.peek()[1] == ')':
                    break
                self.expect('DELIMITER', ',')

        self.expect('DELIMITER', ')')
        body = self.parse_block()

        func_node = Function(ret_type, name, body)
        func_node.params = args
        return func_node

##New one}

    # def parse_function(self) -> Function:
    #     ret_type = self.parse_type()
    #     _, name = self.expect('IDENTIFIER')
    #     self.expect('DELIMITER','(')
    #     args = []
    #     if self.peek()[1] != ')':
    #         while True:
    #             arg_type = self.parse_type()
    #             _, arg_name = self.expect('IDENTIFIER')
    #             args.append((arg_type, arg_name))
    #             if self.peek()[1] == ')':
    #                 break
    #             self.expect('DELIMITER', ',')
    #     self.expect('DELIMITER',')')
    #     body = self.parse_block()
    #     return Function(ret_type, name, body)

    def parse_block(self) -> Block:
        self.expect('DELIMITER','{')
        stmts = []
        while True:
            k,v = self.peek()
            if k == 'DELIMITER' and v == '}':
                break
            stmts.append(self.parse_stmt())
        self.expect('DELIMITER','}')
        return Block(stmts)

    def parse_type(self) -> str:
        parts = []
        while True:
            k, v = self.peek()
            if k == 'KEYWORD' and (v in self.type_modifiers or v in self.type_keywords):
                parts.append(v)
                self.advance()
            elif k == 'OPERATOR' and v == '*':
                parts.append('*')
                self.advance()
            else:
                break
        if not parts:
            raise RuntimeError("Expected type keyword")
        return ' '.join(parts)

    def parse_stmt(self) -> Node:
        k, v = self.peek()

        if k == 'KEYWORD':
            if v == 'if':
                return self.parse_if()
            if v == 'return':
                return self.parse_return()
            if v == 'while':
                return self.parse_while()
            if v == 'do':
                return self.parse_do_while()
            if v == 'for':
                return self.parse_for()
            if v == 'break':
                self.advance()
                self.expect('DELIMITER', ';')
                return BreakStmt()
            if v == 'continue':
                self.advance()
                self.expect('DELIMITER', ';')
                return ContinueStmt()
            if v == 'delete':
                self.advance()
                expr = self.parse_expr()
                self.expect('DELIMITER', ';')
                return DeleteStmt(expr)
            if v in self.type_keywords or v in self.type_modifiers:
                t = self.parse_type()
                _, name = self.expect('IDENTIFIER')
                init = None
                if self.peek()[0] == 'OPERATOR' and self.peek()[1] == '=':
                    self.advance()
                    init = self.parse_expr()
                self.expect('DELIMITER', ';')
                return VarDecl(t, name, init)

        expr = self.parse_expr()
        self.expect('DELIMITER', ';')
        return ExprStmt(expr)

    def parse_if(self) -> IfStmt:
        self.expect('KEYWORD','if')
        self.expect('DELIMITER','(')
        cond = self.parse_expr()
        self.expect('DELIMITER',')')
        then_b = self.parse_stmt_or_block()
        else_b = None
        if self.peek() == ('KEYWORD','else'):
            self.advance()
            else_b = self.parse_stmt_or_block()
        return IfStmt(cond, then_b, else_b)

    def parse_return(self) -> ReturnStmt:
        self.expect('KEYWORD','return')
        expr = None
        if self.peek()[1] != ';':
            expr = self.parse_expr()
        self.expect('DELIMITER',';')
        return ReturnStmt(expr)

    def parse_stmt_or_block(self) -> Node:
        if self.peek() == ('DELIMITER','{'):
            return self.parse_block()
        return self.parse_stmt()

    def parse_while(self) -> WhileStmt:
        self.expect('KEYWORD','while')
        self.expect('DELIMITER','(')
        cond = self.parse_expr()
        self.expect('DELIMITER',')')
        body = self.parse_stmt_or_block()
        return WhileStmt(cond, body)

    def parse_do_while(self) -> DoWhileStmt:
        self.expect('KEYWORD','do')
        body = self.parse_stmt_or_block()
        self.expect('KEYWORD','while')
        self.expect('DELIMITER','(')
        cond = self.parse_expr()
        self.expect('DELIMITER',')')
        self.expect('DELIMITER',';')
        return DoWhileStmt(body, cond)

    def parse_for(self) -> ForStmt:
        self.expect('KEYWORD','for')
        self.expect('DELIMITER','(')

        init = None
        if self.peek()[1] != ';':
            if self.peek()[0] == 'KEYWORD':
                init = self.parse_vardecl_expr()
                self.expect('DELIMITER', ';')
            else:
                expr = self.parse_expr()
                self.expect('DELIMITER',';')
                init = ExprStmt(expr)
        else:
            self.expect('DELIMITER',';')

        cond = None
        if self.peek()[1] != ';':
            cond = self.parse_expr()
        self.expect('DELIMITER',';')

        update = None
        if self.peek()[1] != ')':
            update = self.parse_expr()
        self.expect('DELIMITER',')')

        body = self.parse_stmt_or_block()
        return ForStmt(init, cond, update, body)

    def parse_expr(self) -> Expr:
        return self.parse_assignment()

    def parse_assignment(self) -> Expr:
        node = self.parse_equality()
        if self.peek()[1] == '=':
            self.advance()
            value = self.parse_assignment()
            return BinaryOp('=', node, value)
        return node

    def parse_equality(self) -> Expr:
        node = self.parse_relational()
        while self.peek()[1] in ('==', '!='):
            _, op = self.advance()
            right = self.parse_relational()
            node = BinaryOp(op, node, right)
        return node

    def parse_relational(self) -> Expr:
        node = self.parse_add_sub()
        while self.peek()[1] in ('<', '>', '<=', '>='):
            _, op = self.advance()
            right = self.parse_add_sub()
            node = BinaryOp(op, node, right)
        return node

    def parse_add_sub(self) -> Expr:
        node = self.parse_mul_div()
        while self.peek()[1] in ('+', '-'):
            _, op = self.advance()
            right = self.parse_mul_div()
            node = BinaryOp(op, node, right)
        return node

    def parse_mul_div(self) -> Expr:
        node = self.parse_unary()
        while self.peek()[1] in ('*', '/', '%'):
            _, op = self.advance()
            right = self.parse_unary()
            node = BinaryOp(op, node, right)
        return node

    def parse_unary(self) -> Expr:
        if self.peek()[1] in ('-', '!'):
            _, op = self.advance()
            return UnaryOp(op, self.parse_unary())
        return self.parse_postfix()

    def parse_postfix(self) -> Expr:
        node = self.parse_primary()
        while True:
            k, v = self.peek()
            if v == '.':
                self.advance()
                _, member = self.expect('IDENTIFIER')
                node = MemberAccess(node, member)
            elif v == '->':
                self.advance()
                _, member = self.expect('IDENTIFIER')
                node = PointerAccess(node, member)
            elif v == '[':
                self.advance()
                index = self.parse_expr()
                self.expect('DELIMITER', ']')
                node = ArrayAccess(node, index)
            elif v == '(':
                self.advance()
                args = []
                if self.peek()[1] != ')':
                    while True:
                        args.append(self.parse_expr())
                        if self.peek()[1] == ')':
                            break
                        self.expect('DELIMITER', ',')
                self.expect('DELIMITER', ')')
                node = FuncCall(node, args)
            elif v in ('++', '--'):
                _, op = self.advance()
                node = UnaryOp(op, node)
            else:
                break
        return node

    def parse_vardecl_expr(self) -> VarDecl:
        t = self.parse_type()
        _, name = self.expect('IDENTIFIER')
        init = None
        if self.peek()[1] == '=':
            self.advance()
            init = self.parse_expr()
        return VarDecl(t, name, init)

    def parse_primary(self) -> Expr:
        k, v = self.peek()
        if k == 'NUMBER':
            self.advance()
            return Literal(v)
        if k == 'CHAR':
            self.advance()
            return CharLiteral(v)
        if k == 'STRING':
            self.advance()
            return StringLiteral(v)
        if k == 'IDENTIFIER':
            self.advance()
            return Identifier(v)
        if k == 'DELIMITER' and v == '(':
            self.advance()
            expr = self.parse_expr()
            self.expect('DELIMITER', ')')
            return expr
        raise RuntimeError(f"Unexpected token in primary: {k} {v}")



def expr_to_str(expr: Optional[Expr]) -> str:
    if expr is None:
        return ''
    if isinstance(expr, Literal):
        return expr.value
    if isinstance(expr, Identifier):
        return expr.name
    if isinstance(expr, UnaryOp):
        return f"{expr.op}{expr_to_str(expr.expr)}"
    if isinstance(expr, BinaryOp):
        return f"({expr_to_str(expr.left)} {expr.op} {expr_to_str(expr.right)})"
    if isinstance(expr, CharLiteral):
        return expr.value
    if isinstance(expr, StringLiteral):
        return expr.value
    if isinstance(expr, MemberAccess):
        return f"{expr_to_str(expr.base)}.{expr.member}"
    if isinstance(expr, PointerAccess):
        return f"{expr_to_str(expr.base)}->{expr.member}"
    if isinstance(expr, ArrayAccess):
        return f"{expr_to_str(expr.base)}[{expr_to_str(expr.index)}]"
    if isinstance(expr, FuncCall):
        args = ', '.join(expr_to_str(arg) for arg in expr.args)
        return f"{expr_to_str(expr.func)}({args})"
    return '?'

def print_tree(node: Node, prefix: str = '', is_last: bool = True):
    connector = '└── ' if is_last else '├── '
    if isinstance(node, Program):
        label = 'Program'
    elif isinstance(node, Function):
        label = f"Function {node.ret_type} {node.name}()"
    elif isinstance(node, Block):
        label = 'Block'
    elif isinstance(node, VarDecl):
        init = f" = {expr_to_str(node.init)}" if node.init else ''
        label = f"VarDecl ({node.var_type} {node.name}{init})"
    elif isinstance(node, IfStmt):
        label = 'IfStmt'
    elif isinstance(node, ReturnStmt):
        label = f"ReturnStmt ({expr_to_str(node.expr)})"
    elif isinstance(node, ExprStmt):
        label = 'ExprStmt'
    elif isinstance(node, BreakStmt):
        label = 'BreakStmt'
    elif isinstance(node, ContinueStmt):
        label = 'ContinueStmt'
    elif isinstance(node, DeleteStmt):
        label = f"DeleteStmt ({expr_to_str(node.expr)})"
    elif isinstance(node, WhileStmt):
        label = 'WhileStmt'
    elif isinstance(node, DoWhileStmt):
        label = 'DoWhileStmt'
    elif isinstance(node, ForStmt):
        label = 'ForStmt'
    elif isinstance(node, BinaryOp):
        label = f"BinaryOp ({node.op})"
    elif isinstance(node, UnaryOp):
        label = f"UnaryOp ({node.op})"
    elif isinstance(node, Literal):
        label = f"Literal ({node.value})"
    elif isinstance(node, Identifier):
        label = f"Identifier ({node.name})"
    elif isinstance(node, CharLiteral):
        label = f"CharLiteral ({node.value})"
    elif isinstance(node, StringLiteral):
        label = f"StringLiteral ({node.value})"
    elif isinstance(node, MemberAccess):
        label = f"MemberAccess ({node.member})"
    elif isinstance(node, PointerAccess):
        label = f"PointerAccess ({node.member})"
    elif isinstance(node, ArrayAccess):
        label = "ArrayAccess"
    elif isinstance(node, FuncCall):
        label = "FuncCall"
    else:
        label = node.__class__.__name__
    print(f"{prefix}{connector}{label}")

    children = []
    if isinstance(node, Program):
        children = node.funcs
    elif isinstance(node, Function):
        children = [node.body]
    elif isinstance(node, Block):
        children = node.stmts
    elif isinstance(node, VarDecl) and node.init:
        children = [node.init]
    elif isinstance(node, IfStmt):
        children = [node.cond, node.then_branch] + ([node.else_branch] if node.else_branch else [])
    elif isinstance(node, ReturnStmt) and node.expr:
        children = [node.expr]
    elif isinstance(node, ExprStmt):
        children = [node.expr]
    elif isinstance(node, DeleteStmt):
        children = [node.expr]
    elif isinstance(node, WhileStmt):
        children = [node.cond, node.body]
    elif isinstance(node, DoWhileStmt):
        children = [node.body, node.cond]
    elif isinstance(node, ForStmt):
        if node.init: children.append(node.init)
        if node.cond: children.append(node.cond)
        if node.update: children.append(node.update)
        children.append(node.body)
    elif isinstance(node, BinaryOp):
        children = [node.left, node.right]
    elif isinstance(node, UnaryOp):
        children = [node.expr]
    elif isinstance(node, MemberAccess):
        children = [node.base]
    elif isinstance(node, PointerAccess):
        children = [node.base]
    elif isinstance(node, ArrayAccess):
        children = [node.base, node.index]
    elif isinstance(node, FuncCall):
        children = [node.func] + node.args

    for i, child in enumerate(children):
        last = (i == len(children)-1)
        new_prefix = prefix + ('    ' if is_last else '│   ')
        print_tree(child, new_prefix, last)


#СЮДААА

def cpp_expr(expr: Optional[Expr]) -> str:
    if expr is None:
        return ""
    if isinstance(expr, Literal):
        return expr.value
    if isinstance(expr, Identifier):
        return expr.name
    if isinstance(expr, UnaryOp):
        return f"{expr.op}{cpp_expr(expr.expr)}"
    if isinstance(expr, BinaryOp):
        return f"({cpp_expr(expr.left)} {expr.op} {cpp_expr(expr.right)})"
    if isinstance(expr, CharLiteral):
        return expr.value
    if isinstance(expr, StringLiteral):
        return expr.value
    if isinstance(expr, MemberAccess):
        return f"{cpp_expr(expr.base)}.{expr.member}"
    if isinstance(expr, PointerAccess):
        return f"{cpp_expr(expr.base)}->{expr.member}"
    if isinstance(expr, ArrayAccess):
        return f"{cpp_expr(expr.base)}[{cpp_expr(expr.index)}]"
    if isinstance(expr, FuncCall):
        if isinstance(expr.func, Identifier) and expr.func.name == "printf":
            fmt = ""
            args = []

            if expr.args:
                fmt = cpp_expr(expr.args[0])
                args = expr.args[1:]

            s = fmt.strip('"')

            parts = s.split("%d")
            out = "std::cout << "

            out += '"' + parts[0] + '"'
            for i in range(1, len(parts)):
                out += " << " + cpp_expr(args[i - 1])
                out += ' << "' + parts[i] + '"'

            out += " << std::endl"
            return out

        args = ", ".join(cpp_expr(arg) for arg in expr.args)
        return f"{cpp_expr(expr.func)}({args})"

    return "/*EXPR*/"


def generate_cpp(node: Node, indent: int = 0) -> str:
    pad = "    " * indent

    if isinstance(node, Program):
        output = "#include <iostream>\n#include <string>\nusing namespace std;\n\n"
        for f in node.funcs:
            output += generate_cpp(f) + "\n"
        return output

    # -------- function --------
    if isinstance(node, Function):
        # получаем параметры
        params = ', '.join(f"{t} {n}" for t, n in getattr(node, 'params', []))
        body = generate_cpp(node.body, indent + 1)
        return f"{node.ret_type} {node.name}({params}) {{\n{body}\n}}"

    # -------- block --------
    if isinstance(node, Block):
        output = ""
        for stmt in node.stmts:
            output += pad + generate_cpp(stmt, indent) + "\n"
        return output

    # -------- variable declaration --------
    if isinstance(node, VarDecl):
        init = f" = {expr_to_str(node.init)}" if node.init else ""
        return f"{node.var_type} {node.name}{init};"

    # -------- return statement --------
    if isinstance(node, ReturnStmt):
        expr = expr_to_str(node.expr) if node.expr else ""
        return f"return {expr};"

    # -------- expression statement --------
    if isinstance(node, ExprStmt):
        return expr_to_str(node.expr) + ";"

    # -------- if statement --------
    if isinstance(node, IfStmt):
        s = f"if ({expr_to_str(node.cond)}) {{\n"
        s += generate_cpp(node.then_branch, indent + 1) + pad + "}"
        if node.else_branch:
            s += " else {\n" + generate_cpp(node.else_branch, indent + 1) + pad + "}"
        return s

    # -------- while --------
    if isinstance(node, WhileStmt):
        s = f"while ({expr_to_str(node.cond)}) {{\n"
        s += generate_cpp(node.body, indent + 1) + pad + "}"
        return s

    # -------- do-while --------
    if isinstance(node, DoWhileStmt):
        s = "do {\n"
        s += generate_cpp(node.body, indent + 1) + pad + "} while (" + expr_to_str(node.cond) + ");"
        return s

    # -------- for --------
    if isinstance(node, ForStmt):
        init = generate_cpp(node.init, 0)[:-1] if node.init else ""
        cond = expr_to_str(node.cond) if node.cond else ""
        update = expr_to_str(node.update) if node.update else ""
        s = f"for ({init}; {cond}; {update}) {{\n"
        s += generate_cpp(node.body, indent + 1) + pad + "}"
        return s

    # -------- break --------
    if isinstance(node, BreakStmt):
        return f"{pad}break;\n"

    # -------- continue --------
    if isinstance(node, ContinueStmt):
        return f"{pad}continue;\n"

    # -------- delete --------
    if isinstance(node, DeleteStmt):
        return f"{pad}delete {cpp_expr(node.expr)};\n"

    return "// [unhandled node]"

import subprocess
import tempfile
import os

def compile_and_run_cpp(cpp_code: str) -> str:

    with tempfile.TemporaryDirectory() as tempdir:
        cpp_file = os.path.join(tempdir, "program.cpp")
        # exe_file = os.path.join(tempdir, "program.exe")
        exe_file = os.path.join(tempdir, "program")

        with open(cpp_file, "w", encoding="utf-8") as f:
            f.write(cpp_code)

        compile_proc = subprocess.run(
            ["g++", cpp_file, "-std=c++17", "-o", exe_file],
            capture_output=True,
            text=True
        )

        if compile_proc.returncode != 0:
            return "Compilation error:\n" + compile_proc.stderr

        run_proc = subprocess.run(
            [exe_file],
            capture_output=True,
            text=True
        )

        return run_proc.stdout + run_proc.stderr

#СЮДААА

###OUTOUT{

import tkinter as tk
from tkinter import ttk

def convert_and_run():
    c_code = c_input.get("1.0", tk.END)

    # токенизация и парсинг
    try:
        tokens = tokenize(c_code)
        parser = Parser(tokens)
        ast = parser.parse()
    except Exception as e:
        cpp_output.delete("1.0", tk.END)
        cpp_output.insert(tk.END, f"Parsing error:\n{e}")
        run_output.delete("1.0", tk.END)
        run_output.insert(tk.END, "")
        return

    # генерация ++
    try:
        cpp_code = generate_cpp(ast)
        cpp_output.delete("1.0", tk.END)
        cpp_output.insert(tk.END, cpp_code)
    except Exception as e:
        cpp_output.delete("1.0", tk.END)
        cpp_output.insert(tk.END, f"Code generation error:\n{e}")
        return

    try:
        result = compile_and_run_cpp(cpp_code)
        run_output.delete("1.0", tk.END)
        run_output.insert(tk.END, result)
    except Exception as e:
        run_output.delete("1.0", tk.END)
        run_output.insert(tk.END, f"Execution error:\n{e}")


def enable_clipboard_shortcuts(widget):
    widget.bind("<Control-c>", lambda e: widget.event_generate("<<Copy>>"))
    widget.bind("<Control-x>", lambda e: widget.event_generate("<<Cut>>"))

    def paste_event(e):
        try:
            clipboard = widget.clipboard_get()
            widget.insert(tk.INSERT, clipboard)
        except tk.TclError:
            pass
        return "break"

    widget.bind("<Control-v>", paste_event)
    widget.bind("<Control-a>", lambda e: widget.tag_add("sel", "1.0", "end"))

def make_context_menu(widget):
    menu = tk.Menu(widget, tearoff=0)
    menu.add_command(label="Cut", command=lambda: widget.event_generate("<<Cut>>"))
    menu.add_command(label="Copy", command=lambda: widget.event_generate("<<Copy>>"))
    menu.add_command(label="Paste", command=lambda: widget.event_generate("<<Paste>>"))

    def show_menu(event):
        menu.tk_popup(event.x_root, event.y_root)

    widget.bind("<Button-3>", show_menu)

# --------- GUI ---------
root = tk.Tk()
root.title("C → C++ Converter")

top_frame = ttk.Frame(root)
top_frame.pack(fill=tk.BOTH, expand=True)

c_input = tk.Text(top_frame, width=50, height=25)
c_input.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
scroll_c = tk.Scrollbar(top_frame, command=c_input.yview)
scroll_c.pack(side=tk.LEFT, fill=tk.Y)
c_input.config(yscrollcommand=scroll_c.set)
c_input.insert(tk.END, "// Введите C код здесь\n")

cpp_output = tk.Text(top_frame, width=50, height=25)
cpp_output.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
scroll_cpp = tk.Scrollbar(top_frame, command=cpp_output.yview)
scroll_cpp.pack(side=tk.RIGHT, fill=tk.Y)
cpp_output.config(yscrollcommand=scroll_cpp.set)

run_output = tk.Text(root, height=10)
run_output.pack(fill=tk.BOTH, expand=False)
scroll_run = tk.Scrollbar(root, command=run_output.yview)
scroll_run.pack(side=tk.RIGHT, fill=tk.Y)
run_output.config(yscrollcommand=scroll_run.set)
run_output.insert(tk.END, "Результат выполнения\n")

make_context_menu(c_input)
make_context_menu(cpp_output)
make_context_menu(run_output)

convert_btn = ttk.Button(root, text="Сгенерировать C++ и выполнить", command=convert_and_run)
convert_btn.pack(pady=5)

root.mainloop()

###OUTPUT}

if __name__ == '__main__':

    code = r'''
#include <stdio.h>

int max(int a, int b) {
    if (a > b) {
        return a;
    } else {
        return b;
    }
}


void test() {
    int a = 10;
    a++;
    a--;
    printf("%d", a);
}

void demo() {
    int i = 0;

    for (int j = 0; j < 5; j++) {
        printf("j = %d\n", j);
    }

    while (i < 3) {
        i = i + 1;
    }

    do {
        i = i - 1;
    } while (i > 0);

    char c = 'x';
    const char* s = "hello";

    int a = 10;
    int b = 20;

    int arr2 = 0;
    arr2 = a + b;

    printf("arr2 = %d\n", arr2);
}

int main() {
    demo();
    printf("max(3,7) = %d\n", max(3, 7));
    test();
    return 0;
}
    '''
    tokens = tokenize(code)
    parser = Parser(tokens)
    ast = parser.parse()
    # print_tree(ast)

    print("\n===== TREE =====\n")
    print_tree(ast)

    print("\n===== C++ CODE =====\n")
    cpp_code = generate_cpp(ast)
    print(cpp_code)

    result = compile_and_run_cpp(cpp_code)
    print(result)

    root.mainloop()

