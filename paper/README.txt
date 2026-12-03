Thermal stability of the explicit scale-eight quantum memory in three dimensions
The deterministic layout of Balasubramanian, Davydova and Lin, completed by
two local rules and the details its drawings leave out, keeps its encoded
qubit for a time exponential in L^(1/6) at every sufficiently low
temperature; the proof reduces all local charts at all depths to a finite
list
Seth Douglas and Nidhal Mghirbi
Version 1.0.0, December 2026

Build from this directory with an existing pdfLaTeX installation:
python build.py
The script runs pdflatex three times in a new temporary directory, fails on any
LaTeX warning, undefined reference or overfull or underfull box, and copies the
result to main.pdf. Without Python, run three times:
pdflatex -no-shell-escape -interaction=nonstopmode -halt-on-error main.tex
No bibliography processor, shell escape, or package installation is required.

main.pdf is the built paper; main.tex and the section files it includes form
the complete source. abstract-text.tex is the LaTeX abstract and abstract.txt
its plain-text form.

programs/ holds the finite verification of Appendix A: standard-library Python
(3.8 or later), the intrinsic chart data t-charts.json, the output of a
complete run (output.txt) and SHA256SUMS. It reads the vector figures of
arXiv:2605.10943v1 from the arXiv source archive, downloaded separately from
https://arxiv.org/src/2605.10943v1 (SHA-256 6142872f...; the full digest is in
programs/source.py and is verified). From programs/ run:
python -I -B run_all.py --source ARCHIVE --faults --log output.txt
Exit status 0 means that every test passed and every planted fault was
rejected. Verify the files with: sha256sum -c SHA256SUMS (from programs/).
