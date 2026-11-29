% APMCM 2026 English reference format (submission specifications, p. 2).
% Preserve the research and tool citation numbers. Contest documentation follows the AI entries.

ENTRY
  { address author booktitle doi editor howpublished journal note number
    pages publisher series title url urldate volume year }
  {}
  {}

INTEGERS { name.index name.count entry.count }
STRINGS { names }

FUNCTION {format.names}
{ 'names :=
  names num.names$ 'name.count :=
  #1 'name.index :=
  ""
  { name.index name.count > { #0 } { #1 } if$ }
  { name.index #1 >
      { name.index name.count =
          { name.count #2 > { ", and " * } { " and " * } if$ }
          { ", " * }
        if$
      }
      'skip$
    if$
    names name.index "{ff~}{vv~}{ll}{, jj}" format.name$ *
    name.index #1 + 'name.index :=
  }
  while$
}

FUNCTION {format.authors}
{ author empty$
    { editor empty$ { "" } { editor format.names } if$ }
    { author format.names }
  if$
}

FUNCTION {format.title}
{ title empty$
    { "" }
    { title duplicate$ #-1 #1 substring$ "." =
        { duplicate$ text.length$ #1 - text.prefix$ }
        'skip$
      if$
    }
  if$
}

% The stack contains the entry so far and the next field.
FUNCTION {append.field}
{ duplicate$ empty$
    'pop$
    { swap$ duplicate$ empty$
        'pop$
        { ", " * swap$ * }
      if$
    }
  if$
}

FUNCTION {format.volume}
{ volume empty$
    { "" }
    { volume number empty$ 'skip$ { "(" * number * ")" * } if$ }
  if$
}

FUNCTION {has.page.range}
{ pages 'names :=
  { names empty$ { #0 } { names #1 #1 substring$ "-" = { #0 } { #1 } if$ } if$ }
  { names #2 global.max$ substring$ 'names := }
  while$
  names empty$ { #0 } { #1 } if$
}

% In the verified project library, single numeric journal locators are article IDs.
FUNCTION {format.article.locator}
{ pages empty$
    { "" }
    { has.page.range { pages } { "Article " pages * } if$ }
  if$
}

FUNCTION {format.doi}
{ doi empty$ { "" } { "DOI: \url{https://doi.org/" doi * "}" * } if$ }

FUNCTION {format.url}
{ url empty$ { "" } { "\url{" url * "}" * } if$ }

FUNCTION {format.press}
{ address empty$
    { publisher }
    { publisher empty$ { address } { address ": " * publisher * } if$ }
  if$
}

FUNCTION {print.entry}
{ newline$
  "\bibitem{" cite$ * "}" * write$ newline$
  add.period$ write$ newline$
}

FUNCTION {article}
{ format.authors
  format.title "[J]" * append.field
  journal append.field
  year append.field
  format.volume append.field
  format.article.locator append.field
  format.doi append.field
  print.entry
}

% The specifications do not prescribe a marker for proceedings contributions.
FUNCTION {inproceedings}
{ format.authors
  format.title "[C]" * append.field
  booktitle append.field
  series append.field
  format.volume append.field
  format.press append.field
  year append.field
  pages append.field
  format.doi append.field
  print.entry
}

FUNCTION {book}
{ format.authors
  format.title "[M]" * append.field
  format.press append.field
  year append.field
  pages append.field
  format.doi append.field
  print.entry
}

FUNCTION {is.ai.tool}
{ cite$ "OpenAICodex" =
    { #1 }
    { cite$ "OpenAIChatGPT" = }
  if$
}

FUNCTION {misc}
{ is.ai.tool
    { format.title
      note append.field
      format.authors append.field
      howpublished append.field }
    { format.authors
      format.title append.field
      format.url append.field
      urldate empty$ 'skip$ { "accessed " urldate * append.field } if$ }
  if$
  print.entry
}

FUNCTION {default.type} { misc }

READ

FUNCTION {set.sort.key}
{ is.ai.tool
    { cite$ "OpenAICodex" = { "1 0" } { "1 1" } if$ }
    { cite$ "APMCM2026ProblemD" =
        { "2 0" }
        { author empty$
            { cite$ }
            { author #1 "{vv{ } }{ll{ }}{  ff{ }}{  jj{ }}" format.name$ }
          if$
          "0 " swap$ * "  " *
          year empty$ 'skip$ { year * } if$
          "  " * format.title * }
      if$ }
  if$
  purify$ "l" change.case$ #1 entry.max$ substring$ 'sort.key$ :=
}

ITERATE {set.sort.key}
SORT

FUNCTION {count.entries} { entry.count #1 + 'entry.count := }

ITERATE {count.entries}

FUNCTION {begin.bibliography}
{ preamble$ empty$ 'skip$ { preamble$ write$ newline$ } if$
  "\begin{thebibliography}{" entry.count int.to.str$ * "}" * write$ newline$
}

EXECUTE {begin.bibliography}
ITERATE {call.type$}

FUNCTION {end.bibliography}
{ newline$ "\end{thebibliography}" write$ newline$ }

EXECUTE {end.bibliography}
