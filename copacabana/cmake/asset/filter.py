#!/usr/bin/env python3
##======================================================================================================================
##  SPDX-FileCopyrightText: Copacabana Project Contributors
##  SPDX-License-Identifier: BSL-1.0
##======================================================================================================================
import argparse
import re
import sys


def process_text(text, prefix, namespaces=("_",)):
  """
  Identifies types starting with one of the namespaces, _:: by default (and any leading namespaces)
  and replaces them with '{prefix}_implementation_defined', correctly
  handling C++ template bracket balancing (< >).

  Test Cases:
  # Basic replacement
    >>> process_text("_::simple_type", prefix="lib")
    'lib_implementation_defined'

    >>> # Replacement with explicit namespace
    >>> process_text("lib::_::simple_type", prefix="lib")
    'lib_implementation_defined'

    >>> # Handling const and namespaces
    >>> process_text("const lib::_::simple_type", prefix="lib")
    'const lib_implementation_defined'

    >>> # Handling nested namespaces
    >>> process_text("outer::inner::_::type", prefix="lib")
    'lib_implementation_defined'

    >>> # Handling prefix operators
    >>> process_text("!_::value_of<X>", prefix="lib")
    '!lib_implementation_defined'

    >>> # Handling complex templates
    >>> process_text("_::some_code<T, U, 4 >", prefix="std")
    'std_implementation_defined'

    >>> # Every namespace given is hidden
    >>> process_text("f(lib::detail::a, lib::internal::b)", prefix="lib", namespaces=("detail", "internal"))
    'f(lib_implementation_defined, lib_implementation_defined)'

    >>> # A name that only ends like a hidden one is left unchanged
    >>> process_text("mydetail::a, my_::b", prefix="lib", namespaces=("_", "detail"))
    'mydetail::a, my_::b'
  """
  hidden = '|'.join(re.escape(name) for name in namespaces)
  pattern = re.compile(rf'\b([a-zA-Z0-9_]+::)*(?:{hidden})::[a-zA-Z0-9_]+')
  replacement_token = f"{prefix}_implementation_defined"
  offset = 0
  result = []

  while True:
    match = pattern.search(text, offset)
    if not match:
      result.append(text[offset:])
      break

    result.append(text[offset:match.start()])

    remaining = text[match.end():]
    if remaining.startswith('<'):
      count = 0
      idx = 0
      for char in remaining:
        if char == '<':
          count += 1
        elif char == '>':
          count -= 1
        idx += 1
        if count == 0:
          break

      result.append(replacement_token)
      offset = match.end() + idx
    else:
      result.append(replacement_token)
      offset = match.end()

  return "".join(result)

def name_languages(text):
  """
  Writes the language of a code block before it, if doxygen has no lexer for that language: the pages of doxygen
  do not name it.

  Test Cases:
  # Fence
    >>> print(name_languages("```cmake\\nset(A 1)\\n```"))
    @htmlonly[block]<div data-language="cmake"></div>@endhtmlonly@code{.cmake}
    set(A 1)
    @endcode

    >>> # Block of a comment
    >>> print(name_languages("//! @code{sh}\\n//! ls\\n//! @endcode"))
    //! @htmlonly[block]<div data-language="sh"></div>@endhtmlonly@code{sh}
    //! ls
    //! @endcode

    >>> # Block read from a file
    >>> print(name_languages("@snippet{trimleft} a/CMakeLists.txt tag"))
    @htmlonly[block]<div data-language="cmake"></div>@endhtmlonly@snippet{trimleft} a/CMakeLists.txt tag

    >>> # Language doxygen reads
    >>> name_languages("```cpp\\nf()\\n```\\n@snippet a.cpp tag")
    '```cpp\\nf()\\n```\\n@snippet a.cpp tag'
  """
  language = r'(cmake|sh|bash|json|ya?ml)'
  fence = re.compile(rf'(`{{3,}}|~{{3,}})[ \t]*{language}[ \t]*\n(.*?)\1', re.DOTALL)
  path = rf'\S*(?:CMakeLists\.txt|\.{language})\b'
  block = re.compile(rf'[@\\](?:code\{{\.?{language}\}}|(?:snippet|include)\S*[ \t]+{path})')

  def mark(match):
    name = match[1] or match[2] or "cmake"
    return f'@htmlonly[block]<div data-language="{name}"></div>@endhtmlonly{match[0]}'

  return block.sub(mark, fence.sub(r'@code{.\2}\n\3@endcode', text))

def main():
  parser = argparse.ArgumentParser(description="Filter C++ implementation details for Doxygen.")
  parser.add_argument("file", nargs="?", help="Input file to process")
  parser.add_argument("--test", action="store_true", help="Run doctests")
  parser.add_argument("-p", "--prefix", required=True, help="Prefix for the replacement string")
  parser.add_argument("--namespaces", default="_", help="Comma-separated names of the namespaces to hide, _ by default")

  args = parser.parse_args()

  if args.test:
    import doctest
    result = doctest.testmod(optionflags=doctest.NORMALIZE_WHITESPACE)
    if result.failed == 0:
      print(f"Success: All {result.attempted} tests passed.")
    sys.exit(0)

  if not args.file:
    parser.print_help()
    sys.exit(1)

  try:
    with open(args.file, 'r') as f:
      content = f.read()

    namespaces = [name for name in args.namespaces.split(",") if name] or ["_"]
    print(name_languages(process_text(content, prefix=args.prefix, namespaces=namespaces)), end='')
  except FileNotFoundError:
    sys.stderr.write(f"Error: File {args.file} not found.\n")
    sys.exit(1)

if __name__ == "__main__":
  main()
