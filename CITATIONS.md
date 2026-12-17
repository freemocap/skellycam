# Citations

This file gives the form of a citation marker and of a bibliography entry. Section 5 of
[`AGENTS.md`](AGENTS.md#5-decision-log) tells which source gets a marker, and which bibliography file
holds its entry.

## Marker

- Put the marker next to the statement that the source supports.
- A marker is the key with `@` before it, in square brackets: `[@<key>]`.
- Put a semicolon between two keys of a group: `[@<key1>; @<key2>]`.
- Put a locator after a comma: `[@<key>, p. 3]`.
- A marker group must close on its line.
- A marker is not a link. Do not put a URL in parentheses after it.
- A key starts with a letter. It contains only letters, digits and the characters `_:.+-`.

## Entry

- The file is biblatex. Use a regular entry type of the biblatex manual or its alias.
- Write each value in braces, for example `@misc{<key>, title = {<title>}, ...}`. Do not use a value
  in double quotes, `#` or `@string`.
- Each entry must have `title`, `author` or `editor`, `url`, `urldate`, `review` and `claim`.
- `url` is an `http` or `https` address.
- `urldate` is the date when you read the source, in the form `YYYY-MM-DD`. It is not the date of
  publication.
- `review` tells how much of the source you read: `metadata`, `abstract`, `excerpt`, `full-text` or
  `source-code`. `source-code` means that you read the code. It does not mean that you ran it.
- For `metadata`, `abstract` or `excerpt`, add a `note` that tells which part you read.
- `claim` tells which statement the source supports.
- Write only the metadata that you checked. Do not write a publication date or a DOI that you did not
  see. A `year` has four digits. A `doi` is a bare DOI, for example `10.1234/abc`.
- Two entries must not have the same `url` or the same `doi`.
- An entry for a source in a repository points to a commit or a release, not to a branch that moves.
- Give the licence of a source, of a model and of a dependency in different statements.

## An entry with no citation

When no file cites an entry, give it a citation only when all three are true. Delete each other entry.

1. The source is an external document. A PR, a commit or a source tree of a repository of the project
   is not an external document. Its record is the PR page or the git history.
2. This repository owns the subject. If another repository owns it, send the entry to the owner as a
   request. Delete it here when the owner has answered, not before.
3. The subject still exists. For a built thing, the code that it supports is at HEAD. For a refused
   option or an option that is not built, a contributor can propose it again.

For a built thing, put the citation next to the statement, and keep the entry in `references.bib`.
For a refused option or an option that is not built, a research note cites the entry, and the entry
is in `research/references.bib`. The note gives the option, the status (`refused` or `not built`)
and the reason with its decision entry or commit. If nobody wrote the reason, the note says
"Reason: not recorded" and gives the commit that added the source.
In a repository with no `research/` module, the decision entry that refused the option, or did not
build it, cites the entry. The entry stays in `references.bib`.
The commit that deletes an entry gives each deleted key and its reason in its body.

## Check

`uv run pytest tools/tests` runs `tools/tests/test_references_repo.py`. It checks the markers of the
tracked files and the two bibliography files. Its docstring gives its rules.
`python -B tools/check_references.py` checks only the `references.bib` of the repository root. It
walks the file system, so it also reads the files that git ignores.
The checks find a syntax error and a key with no entry. They cannot find a false claim or an address
that does not open.
