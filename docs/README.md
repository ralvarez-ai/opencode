# Documentation

Index and conventions for this repository's `docs/` tree. One folder per
document type; the folder and the frontmatter tell you the state.

| Folder | Holds |
|---|---|
| `backlog/` | One file per item: `project.md` plus `pending/`, `active/`, `done/`, `archive/` |
| `templates/` | The template for each document type |

Rules: frontmatter on every document except this file and `templates/`,
relative links, a new document rather than an edit to a dated one, and
kebab-case names. Move a file to change its state (`git mv`), never rewrite a
closed record.

The tree follows the `docs-architect` skill (pinned in `.rsk/SKILLS.md`); its
`docs_lint.py` checks frontmatter, links and orphans.

## backlog/

| File | Holds |
|---|---|
| [project.md](backlog/project.md) | Sections of the backlog. Items are the files under `pending/`, `active/`, `done/` and `archive/` |

## Diagrams

Three surfaces, one diagram per surface. A diagram that belongs to a doc page is an
inline fenced Mermaid block (GitHub renders fences in place); a diagram browsed on its
own is a `.mmd` file (GitHub renders `.mmd` file views natively); a complex layout is a
`.d2` source rendered to `.svg` and committed. Commit source and rendered `.svg`
together; edit the source, never the SVG; never gitignore the `.svg`. Render with
`task docs:diagrams` (d2 required; mmdc optional for local `.mmd` exports). Sources
live under `docs/diagrams/`; group into domain subfolders as they grow. Conventions:
the d2-architect skill.
