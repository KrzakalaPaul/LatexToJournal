# LaTeX To Journal: one folder to rule them all

Flatten a structured LaTeX project into a single folder suitable for journal submission.

Resolves recursively:

* `\input{...}`
* `\include{...}`
* `\includegraphics{...}`
* `\bibliography{...}`
* `\addbibresource{...}`

Copies all referenced `.tex`, images, and `.bib` files into one directory and rewrites paths automatically.

---

## Usage

Basic:

```bash
python cleaner.py demo
```
If some of your files have the same name add this option 

```bash
python cleaner.py demo --safe-names
```

---

## Limitations

* Assumes `main.tex` is in the root of the provided folder
* Does not process `\graphicspath`
* Regex-based parsing (not a full LaTeX parser)

---

## Quick Test

```bash
python cleaner.py demo
python cleaner.py demo --safe-names
```

Inspect `demo_flat/` to see the result.
