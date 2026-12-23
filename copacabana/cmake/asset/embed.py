#!/bin/env python3
##======================================================================================================================
##  SPDX-FileCopyrightText: Copacabana Project Contributors
##  SPDX-License-Identifier: BSL-1.0
##======================================================================================================================
"""
This script pre-processes files to aggregate every matching includes to
create a single file by removing extra includes guard, C comments and other noises.
"""

import argparse
import os.path
import re
import sys

# defaults paths to look for includes
default_includes_path = ['.']

# pp tokens regexp
r_escape_line = re.compile(r'^.*\\\n$')
r_empty_line = re.compile(r'^[ \t]*\n$')
r_pp_include = re.compile(r'^\s*#\s*include\s+["|<](.*)["|>]$')
r_pp_ifndef = re.compile(r'^\s*#\s*ifndef\s+(.*)\s*$')
r_pp_if_defined = re.compile(r'^\s*#\s*if\s+defined\(\s*(.*)\s*\)\s*$')
r_pp_if = re.compile(r'^\s*#\s*if.*$')
r_pp_endif = re.compile(r'^\s*#\s*endif.*$')
r_pp_define = re.compile(r'^\s*#\s*define\s+(.*)\s*$')
r_pp_pragma_once = re.compile(r'^\s*#\s*pragma\s+once\s*$')
r_pp_any = re.compile(r'^\s*#')
r_raw_prefix = re.compile(r'(?:u8|[uUL])?R$')
r_word_end = re.compile(r'\w$')

# globals
will_escape = False
guard_stack = []
included_files = []
keep_guard = True
keep_comments = True
in_C_block_comments = False
raw_string_end = None

"""
Parse options. Here is the list of supported options:
    see `help`(s)
"""
def parse_opts(args):
    p = argparse.ArgumentParser(
            description='Aggregates headers into one single file')
    p.add_argument('-I', type=str, action='append', metavar='<dir>', default=[], dest='includes_path',
            help='Add the specified directory to the search path for include files')
    p.add_argument('-v', dest='verbose', action='store_true', default=False,
            help='Enable verbose mode, useful for debugging')
    p.add_argument('--include-match', type=str, metavar='<regexp>', default='.*', dest='r_include',
            help='The regexp to match includes that will be expanded')
    p.add_argument('--guard-match', type=str, metavar='<regexp>', default='^.*_INCLUDED$', dest='r_guard',
            help='The regexp to match includes guard')
    p.add_argument('-o', type=argparse.FileType('w'), metavar='<output-file>', dest='output', default=sys.stdout,
            help='The output file')
    p.add_argument('--depfile', type=str, metavar='<depfile>', dest='depfile',
            help='Write the files read to <depfile>, as dependencies of the output file')
    p.add_argument('filename', type=str, metavar='<input-file>',
            help='The file to preprocess')

    opts = p.parse_args(args)
    opts.r_guard = re.compile(opts.r_guard)
    opts.r_include = re.compile(opts.r_include)
    return opts

"""
Print only if 'verbose' option is enabled
"""
def vprint(opts, what):
    if opts.verbose:
        sys.stderr.write('verbose: {}\n'.format(what))

"""
Try to find a valid path for the given filename, if not found then exit
"""
def get_path_for(f, opts):
    for path in opts.includes_path:
        path = os.path.join(path, f)
        vprint(opts, 'try to include: {}'.format(path))
        if os.path.isfile(path):
            return path
    sys.stderr.write('{}: file not found! aborting.\n'.format(f))
    sys.exit(1)

"""
The line without its comments, its string, raw string and character literals kept whole, and the state of a block
comment or a raw string carried to the next line
"""
def strip_comments(line):
    global in_C_block_comments
    global raw_string_end

    out, i, n = [], 0, len(line)
    while i < n:
        if raw_string_end is not None:
            end = line.find(raw_string_end, i)
            if end < 0:
                out.append(line[i:])
                break
            out.append(line[i:end + len(raw_string_end)])
            i = end + len(raw_string_end)
            raw_string_end = None
        elif in_C_block_comments:
            end = line.find('*/', i)
            if end < 0:
                break
            in_C_block_comments = False
            i = end + 2
        elif line.startswith('//', i):
            break
        elif line.startswith('/*', i):
            in_C_block_comments = True
            i += 2
        elif line[i] == '"':
            prefix = r_raw_prefix.search(line, 0, i)
            opening = line.find('(', i)
            if prefix and opening > 0 and not r_word_end.search(line, 0, prefix.start()):
                raw_string_end = ')' + line[i + 1:opening] + '"'
                out.append(line[i:opening + 1])
                i = opening + 1
            else:
                i = literal_end(line, i, '"', out)
        # Do not read a quote after a digit or a letter as a character literal: 1'000 separates digits.
        elif line[i] == "'" and not (i > 0 and (line[i - 1].isalnum() or line[i - 1] == '_')):
            i = literal_end(line, i, "'", out)
        else:
            out.append(line[i])
            i += 1
    return ''.join(out)

"""
Copy the literal opening at i, escapes included, and give back where it ends
"""
def literal_end(line, i, quote, out):
    j = i + 1
    while j < len(line) and line[j] != quote:
        j += 2 if line[j] == '\\' else 1
    out.append(line[i:j + 1])
    return j + 1

"""
Preprocess a single line
"""
def pp_line(line, output, opts):
    global will_escape
    global keep_guard
    global keep_comments

    is_escaped = will_escape
    will_escape = False
    if r_empty_line.match(line):
        # skip empty lines
        return
    # the comments above the first preprocessor line of the main file are its license, and stay
    if keep_comments and r_pp_any.match(line):
        keep_comments = False
    if not keep_comments:
        code = strip_comments(line.rstrip('\n'))
        if code != line.rstrip('\n'):
            # Do not drop a line that held a comment alone after a continued line: its end closes the macro, as the
            # /**/ that ends a multi-line #define.
            if not code.strip() and not is_escaped:
                return
            line = code.rstrip() + '\n'
    # #include
    m = r_pp_include.match(line)
    if m and opts.r_include.match(m.group(1)):
        keep_guard = False
        path = get_path_for(m.group(1), opts)
        pp_file(path, output, opts)
        return
    # we keep the guard only for the very first preprocessed file
    if not keep_guard:
        # #pragma once
        if r_pp_pragma_once.match(line):
            return
        # #ifndef / #if defined(...)
        m = r_pp_ifndef.match(line) or r_pp_if_defined.match(line)
        if m and opts.r_guard.match(m.group(1)):
            # we've found a new include guard, add a new counter to
            # keep track of it!
            guard_stack.append(1)
            return
        # #{if,ifndef} / #endif (pairs)
        if len(guard_stack):
            if r_pp_if.match(line):
                guard_stack[-1] += 1
            elif r_pp_endif.match(line):
                guard_stack[-1] -= 1
                if guard_stack[-1] < 0:
                    sys.stderr.write('non matching #endif found! aborting.')
                    sys.exit(1)
                if guard_stack[-1] == 0:
                    # we hit the 'endif' part of the guard, so pop it from
                    # the stack counter and do not print it!
                    guard_stack.pop()
                    return
            # define (guard)
            # we do check this one only if we have a valid stack counter
            # DO NOT PUT IT OUTSIDE OF THE `if len(guard_stack):`
            m = r_pp_define.match(line)
            if m and opts.r_guard.match(m.group(1)):
                return
    # add missing '\n' if needed, for example:
    #
    # '/* foo */\n'
    # gets turned into:
    # ''
    #
    # also:
    #
    # #define foo\
    # /**/
    # gets turned into:
    # #define foo
    # '\n'
    #
    if (is_escaped or len(line) > 0) and '\n' not in line:
        line += '\n'
    # check if the current line escape the next one
    if r_escape_line.match(line):
        will_escape = True
    # everything has been checked now! so we can print the current line
    output.write(line)

"""
Preprocess the file here!
"""
def pp_file(f, output, opts):
    # use the absolute version of the filename to always get the same path
    # e.g. ./foo.h == foo.h == bar/../foo.h
    f = os.path.abspath(f)
    if f in included_files:
        # if included, then do not process it!
        return
    included_files.append(f)
    vprint(opts, 'preprocessing: {}'.format(f))
    try:
        with open(f, 'r') as f:
            dirname = os.path.dirname(f.name)
            opts.includes_path.append(dirname)
            for line in f.readlines():
                pp_line(line, output, opts)
            opts.includes_path.remove(dirname)
    except IOError as e:
        sys.stderr.write(str(e) + '\n')
        sys.exit(1)

"""
Write the files read as the dependencies of the output file, in the syntax of a Makefile
"""
def write_depfile(opts):
    def escape(path):
        return re.sub(r'([ #])', r'\\\1', path.replace('\\', '/').replace('$', '$$'))
    with open(opts.depfile, 'w') as depfile:
        read = ' \\\n  '.join(escape(f) for f in included_files)
        depfile.write('{}: {}\n'.format(escape(os.path.abspath(opts.output.name)), read))

"""
The top-level function
"""
def embed():
    args = sys.argv[1:]
    for path in default_includes_path:
        args.append('-I')
        args.append(path)
    opts = parse_opts(args)
    pp_file(opts.filename, opts.output, opts)
    if opts.depfile:
        write_depfile(opts)

# The entry point!
if __name__ == '__main__':
    embed()
