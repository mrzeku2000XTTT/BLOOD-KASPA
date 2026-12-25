"""Fail-closed translation for a pinned Rust all-u64 record and pure associated constructors."""
import argparse
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import re

SOURCE = 'consensus/smt-store/src/processor.rs'
DIGEST = '25ebb900e4456c8007422ade85a319f8b14615b1d133b64172ab844d83d7cca4'
RECORD = 'SmtReadBounds'
START = '#[derive(Clone, Copy, Debug, PartialEq, Eq)]\npub struct SmtReadBounds {'
STOP = '\nimpl From<RangeInclusive<u64>> for SmtReadBounds {'
def pinned_slice(path):
    data = (Path(path) / SOURCE).read_bytes()
    if sha256(data).hexdigest() != DIGEST:
        raise ValueError('unreviewed upstream content')
    s = data.decode()
    if s.count(START) != 1 or s.count(STOP) != 1:
        raise ValueError('ambiguous declaration range')
    return s[s.index(START):s.index(STOP)].rstrip() + '\n'

# Discard only whitespace and single-line doc comments. Lexing gaps are fatal.
TOKEN = re.compile(r'\s+|///[^\n]*|[A-Za-z_][A-Za-z_0-9]*|[0-9]+|->|[][(){}#:,.]')
def tokenize(text):
    result = []
    i = 0
    while i < len(text):
        m = TOKEN.match(text, i)
        if m is None:
            raise ValueError(f'unsupported token at {i}')
        t = m.group()
        if not t.isspace() and not t.startswith('///'):
            result.append(t)
        i = m.end()
    return result

@dataclass(frozen=True)
class Field:
    name: str
@dataclass(frozen=True)
class Const:
    value: int
@dataclass(frozen=True)
class Sub:
    a: object
    b: object
@dataclass
class Method:
    name: str
    params: list
    fields: dict
@dataclass
class Record:
    name: str
    fields: list
    methods: list

class Parser:
    def __init__(self, text):
        self.ts = tokenize(text)
        self.i = 0
    def peek(self):
        return self.ts[self.i] if self.i < len(self.ts) else None
    def accept(self, t):
        if self.peek() == t:
            self.i += 1
            return True
        return False
    def expect(self, *tokens):
        for t in tokens:
            if not self.accept(t): raise ValueError(f'expected {t}, got {self.peek()}')
    def identifier(self):
        s = self.peek() or ''
        if not re.fullmatch(r'[a-z][a-z0-9_]*', s): raise ValueError('expected identifier')
        self.i += 1
        return s
    def atom(self, params):
        s = self.peek() or ''
        if s in params:
            self.i += 1
            return Field(s)
        if re.fullmatch(r'(?:0|[1-9][0-9]{0,19})',s) and int(s) < 2**64:
            self.i += 1
            return Const(int(s))
        raise ValueError('expected typed parameter or u64 literal')
    def expr(self, params):
        e = self.atom(params)
        while self.accept('.'):
            self.expect('saturating_sub','(')
            e = Sub(e, self.atom(params))
            self.expect(')')
        return e
    def decls(self, fields, end):
        names = []
        while self.peek() != end:
            if fields: self.expect('pub')
            name = self.identifier()
            if name in names: raise ValueError('duplicate name')
            self.expect(':','u64')
            names.append(name)
            if not self.accept(','): break
        if not names: raise ValueError('empty declaration list')
        self.expect(end)
        return names
    def parse(self):
        self.expect(*tokenize('#[derive(Clone, Copy, Debug, PartialEq, Eq)] pub struct'))
        record = self.peek() or ''
        if not re.fullmatch('[A-Z][a-zA-Z0-9]*',record): raise ValueError('unsupported record name')
        self.expect(record,'{')
        fields = self.decls(True,'}')
        self.expect('impl',record,'{')
        methods = []
        while self.peek() != '}':
            self.expect('pub','const','fn')
            name = self.identifier()
            if any(m.name == name for m in methods): raise ValueError('duplicate method')
            self.expect('(')
            params = self.decls(False,')')
            self.expect('->','Self','{','Self','{')
            inits = {}
            while self.peek() != '}':
                f = self.identifier()
                if f not in fields or f in inits: raise ValueError('invalid field initializer')
                if self.accept(':'): e = self.expr(params)
                elif f in params: e = Field(f)
                else: raise ValueError('undeclared shorthand')
                inits[f] = e
                if not self.accept(','): break
            if set(inits) != set(fields): raise ValueError('missing field')
            self.expect('}','}')
            methods.append(Method(name,params,inits))
        self.expect('}')
        if self.peek() is not None or not methods: raise ValueError('unconsumed tokens or empty impl')
        return Record('R'+record,fields,methods)

def emit_expr(e):
    if isinstance(e, Field): return 'arg_'+e.name
    if isinstance(e, Const): return str(e.value)
    if isinstance(e, Sub): return 'sat_sub('+emit_expr(e.a)+', '+emit_expr(e.b)+')'
    raise ValueError('unexpected AST')

def emit(r):
    out = ['namespace kaspa.recordport','','// Generated from pinned Rust input; do not hand edit.',
           '@derive(Copy) pub struct '+r.name+' { '+', '.join('fld_'+f+': u64' for f in r.fields)+' }','',
           'fn sat_sub(a: u64, b: u64) -> u64 {','    if a < b { return 0 }','    a - b','}','']
    for m in r.methods:
        out += ['pub fn ctor_'+m.name+'('+', '.join('arg_'+p+': u64' for p in m.params)+') -> '+r.name+' {',
                '    '+r.name+' { '+', '.join('fld_'+f+': '+emit_expr(m.fields[f]) for f in r.fields)+' }','}','']
    return '\n'.join(out)

if __name__ == '__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--repo',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--rust-slice',type=Path)
    a=p.parse_args()
    text=pinned_slice(a.repo)
    code=emit(Parser(text).parse())
    a.out.write_text(code)
    if a.rust_slice: a.rust_slice.write_text(text)
