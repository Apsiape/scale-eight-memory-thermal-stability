# Thermal stability of the explicit scale-eight quantum memory in three dimensions

## The deterministic layout of Balasubramanian, Davydova and Lin, completed by two local rules and the details its drawings leave out, keeps its encoded qubit for a time exponential in L^(1/6) at every sufficiently low temperature; the proof reduces all local charts at all depths to a finite list

Seth Douglas and Nidhal Mghirbi. Preprint, version 1.1.0, December 2026. [Archive DOI](https://doi.org/10.5281/zenodo.24802810) (all versions); version 1.1.0: [10.5281/zenodo.24981353](https://doi.org/10.5281/zenodo.24981353); version 1.0.0: [10.5281/zenodo.24802811](https://doi.org/10.5281/zenodo.24802811).

## Abstract

Balasubramanian, Davydova and Lin built a three-dimensional local stabilizer memory whose qubit survives for a time growing without bound at every sufficiently low fixed temperature, using a random embedding. They also sketched a deterministic layout that dilates the lattice by eight per step and left its lifetime open; Hayden named its thermal and perturbative stability a natural first target. Yuan has since given a different explicit family in every dimension D >= 3, nesting layer codes, with almost optimal lifetime. We prove the thermal half for the scale-eight layout. On the even levels of the completed layout, the thermally encoded seed qubit survives for a time exp(c L^(1/6)), where L is the linear size, at every sufficiently low fixed temperature and for every Gibbs-preserving Lindblad bath whose generator has norm polynomial in the number of qubits and whose jumps are sums of single-qubit Pauli operators multiplied by functions of the syndrome observables; for the Metropolis bath of all single-qubit X and Z moves the lifetime is exp(Theta(L^(1/6))) at every fixed trace-distance tolerance below one half. Completing the layout takes two local rules, besides a cap that the drawings of one gadget omit and the abstract incidences that the drawings leave open. Two pages of the published recursive gadget turn a corner on a common segment, contradicting a step of the embedding induction; we reroute one page inside its box. At the third doubling a complete flat disk of the translated copy passes through an inherited recursive box, which the printed rule would cut out; we keep it and subdivide it ordinarily. For the completed layout we prove the decoder hypotheses at every depth by reducing all local charts at all depths to a finite list, which a published program verifies in exact arithmetic. The temperature threshold exists but is not computed, and perturbative stability remains open.

## Results

- **Theorem A (thermal memory of the completed scale-eight layout).** Let H_{2k} be the stabilizer Hamiltonian of the completed layout at level 2k, with energy one per violated parity check. Encode the seed qubit thermally, decode by a partial trace, and let the state evolve under −i[H_{2k}, ·] + 𝓛, where the Gibbs state is stationary for 𝓛, ‖𝓛‖_{1→1} ≤ poly(n_{2k}), and every jump operator of 𝓛 and its adjoint is a sum of single-qubit Pauli operators, each multiplied on either side by functions of the syndrome observables. There are β_0 < ∞ and c > 0, independent of k, such that for every β ≥ β_0 and every 0 < ε < 1 the decoded state stays within trace distance ε of the initial one up to a time τ_ε with log τ_ε ≥ c L_{2k}^{1/6} − O(log L_{2k}) − log(1/ε), and log τ_ε = Ω(n_{2k}^{1/18}). For the Metropolis bath of all single-qubit X and Z moves, log τ_ε = Θ(L_{2k}^{1/6}) for every fixed 0 < ε < 1/2 (Proposition 6.8); for this bath a decoded state never moves by 1/2 or more.
- **Theorem B (closure and decoder hypotheses).** For the completed layout, at every level, the refinement and doubling steps are well defined, the boxes are pairwise disjoint, and every local chart belongs to the finite list of Table 3, an inherited recursive box holding its native germ and at most one transverse disk of the other copy (G5); the front and back cut sheets of every doubling are identified compatibly with the bands (G1), and every face defect yields at most one token under inverse refinement (G2); at every rib vertex the strong trace map is injective onto the vertical code and the weak jump map has the vertical code as its image (G3); the two seed readings have representatives on opposite sides at distance at least 8^{j−1}·27/49 + 316/49 at every level j ≥ 1, they pair to one, and a difference of two error histories in a cube of diameter d descends to a cube of diameter at most d/8 + C per level, on every background (G4). Consequently the syndrome descents of both face sheaves halve every finite set of face defects over each pair of levels (for the opposite sheaf after one initial strong step), with each output determined by a bounded neighbourhood of the input.
- **Propositions 1.1 and 1.2 (the two repairs).** In the outputs of Figures 22 and 23 of Balasubramanian, Davydova and Lin, the dark page and the bright page each turn a right angle on the segment {16}×{0}×[0,2], which lies outside every box of the next level, contrary to their Claim 6.11; the configuration is produced at the fourth refinement from the seed, a weld plane crosses it at the fifth doubling, and exchanging the dark page on the boundary of the cuboid [14,16]×[0,2]×[−2,2] removes it. After a full application of their Figure 21, at the next doubling some child box of the front or of the translated copy meets a page of the other copy exactly in the complete disk through the midplane of the box, whatever the orientation of the chart; on the seed, Figure 21 is applied in full at the third refinement, and the disk lies in the plane z = 1 around (256, 158, 1). The printed rule that a gadget modifies the portion of the complex inside its box would cut that disk out of its sheet; keeping it and subdividing it ordinarily is consistent at every depth.
- **The completed layout (Definition 3.3).** The published construction with the cap of the recursive gadgets that the drawings omit, the cuboid reroute, the intrinsic incidences that the drawings leave open (given by `paper/programs/t-charts.json`), the disk-retention rule and a fixed rule for chart frames. It keeps the seed, the scale, the weld planes, the box placements, the colours and all the gadget figures away from the two repairs.
- **The finite list (Theorem 4.1).** An induction over the levels, in the spirit of Lemma 6.9 of Balasubramanian, Davydova and Lin, whose hypothesis records what each box contains, the optional disk included: every box core is an integral segment or square, the boxes are disjoint, every lattice unit square and unit segment outside the boxes is a simple structure, and every box holds the germ listed for its type. Every case analysis ends in one of finitely many chart types, and face degrees, flags per unit cube and polygon sizes are bounded independently of the level.
- **The decoder (Section 5).** A single defect at a split four-page seam can produce two charges in adjacent bands, so a one-step bound fails; the two charges are carried as one two-arm token through the next weld (Lemma 5.8), and a labelling chosen colour class by colour class, with 125 colours, keeps the total cost of the tokens at most half their number (Lemma 5.9). The vertex sector is handled through the face syndromes of the opposite sheaf by a local change of representation (Lemma 6.1).
- **The lifetime (Section 6).** Under the Gibbs state at β > log 2 every set A of faces satisfies P(A ⊆ s) ≤ q^{|A|}, q = e^{−β}/(1 − e^{−β}) (Lemma 6.2); at low temperature a count of connected witnesses bounds the probability that the descent of a Gibbs syndrome survives K contracting steps by 2 r_0 2^{−2^K} (Lemma 6.3); dressed logical operators are protected off that event (Lemma 6.5), and the dynamical bound of Chesi, Loss, Bravyi and Terhal (Theorem 6.6) turns this into the lower bound. The matching upper bound for the Metropolis bath comes from a logical path with energy barrier O(2^k) and length exp(O(k)) (Lemma 6.7) and a canonical-path estimate on one signed logical block (Proposition 6.8).
- **The finite verification (Appendix A).** `paper/programs/` holds standard-library Python that reads the vector figures 21–30 of arXiv:2605.10943v1 from its source archive, lifts every rectangular fill to its unique lattice rectangle, computes the level-three disk by translating the output of Figure 21 and intersecting it with the open child boxes, and computes in exact arithmetic the residues and simplicity of edges, the successor germs, the core placements, the trace conditions and the intrinsic charts of `t-charts.json` (Table 4); it then plants 29 faults one at a time and requires each to be rejected.
- **Credit and scope.** The scale-eight layout, its seed, gadgets and colours (their Section 6), and the strategy of the lifetime proof (coarse-graining maps that halve the syndrome over two steps, a count of connected witnesses against the Gibbs weight, the thermal encoding with dressed logical operators, and the dynamical bound of Chesi, Loss, Bravyi and Terhal) are those of Balasubramanian, Davydova and Lin (arXiv:2605.10943v1); this paper supplies the two repairs, the reduction of all charts to a finite list, the decoder hypotheses at every depth and the resulting thermal lifetime. The temperature threshold β_0 exists but is not computed; the theorem is stated on even levels; the layout is site dependent; the encoding is thermal. Perturbative stability of the scale-eight family, which Hayden lists among the open problems (arXiv:2611.21749v1, Section 8.3), remains open. Yuan (arXiv:2612.02133v1) constructs a different explicit family in every dimension D >= 3, by nesting layer codes, with logarithmic lifetime of order L^(D-2) up to polylogarithmic factors; in three dimensions its lifetime is far longer than that of the scale-eight layout.

## Archive contents

- `paper/` contains the manuscript PDF (`main.pdf`), the LaTeX sources (`main.tex` and the section files it includes), the plain-text abstract (`abstract.txt`), the build script `build.py` and build instructions (`README.txt`).
- `paper/programs/` contains the finite computation of Appendix A: the standard-library Python programs (`run_all.py` and the modules it calls), the intrinsic chart data `t-charts.json`, the output of a complete run (`output.txt`) and `SHA256SUMS` for these files.
- The root contains citation metadata, licensing information and `SHA256SUMS`, the SHA-256 digest of every distributed file except the checksum list itself. Verify it from the archive root with `sha256sum -c SHA256SUMS`.

## Build the paper

From `paper/`, with Python 3.8 or later and an existing pdfLaTeX installation:

```sh
python build.py
```

The script runs pdfLaTeX three times in a new temporary directory, stops on any LaTeX warning, undefined reference, or overfull or underfull box, and copies the result to `main.pdf`. Without Python, run three pdfLaTeX passes from `paper/`:

```sh
pdflatex -no-shell-escape -interaction=nonstopmode -halt-on-error main.tex
pdflatex -no-shell-escape -interaction=nonstopmode -halt-on-error main.tex
pdflatex -no-shell-escape -interaction=nonstopmode -halt-on-error main.tex
```

MiKTeX users may add `-disable-installer`. No bibliography program, external images or shell escape is required; the figure is drawn with TikZ. [Build instructions](paper/README.txt)

## Run the programs

The programs need Python 3.8 or later, its standard library only, and the arXiv source archive of Balasubramanian, Davydova and Lin, version 1, downloaded from https://arxiv.org/src/2605.10943v1; the archive is not redistributed here. The programs compare its SHA-256 digest with `6142872fd5b9025df813dcc740effea1b547e8496333a4ba9810dba35bb6419d` before reading it. From `paper/programs/`, with `ARCHIVE` the path of the downloaded file:

```sh
python -I -B run_all.py --source ARCHIVE --faults --log output.txt
```

The run takes about eight seconds. It runs every test of Table 4 and then plants 29 faults, one at a time, each of which must be rejected; exit status 0 means that every test passes and every fault is rejected. `output.txt` is the output of such a run. Verify the program files from `paper/programs/` with `sha256sum -c SHA256SUMS`.

## Note on AI assistance

The language models Claude Opus 5.5, Claude Fable 5.2, GPT-6.2 Sol and GPT-6.2 Astra assisted with this work; the authors take responsibility for every claim (see "How this work was done" in the paper).

## Versions

- 1.1.0 (8 December 2026): the abstract, the introduction (with Table 1) and Section 7 credit Yuan, arXiv:2612.02133v1, posted on 1 December 2026, which constructs explicit self-correcting memories in every dimension D >= 3 with almost optimal lifetime; the abstract of version 1.0.0 still posed the general question of an explicit three-dimensional layout with unbounded lifetime as open. The line on AI assistance now wraps. No theorem, proof or program changed.
- 1.0.0 (3 December 2026): first version.

## Citation and license

Douglas, Seth, and Nidhal Mghirbi (2026). *Thermal stability of the explicit scale-eight quantum memory in three dimensions: the deterministic layout of Balasubramanian, Davydova and Lin, completed by two local rules and the details its drawings leave out, keeps its encoded qubit for a time exponential in L^(1/6) at every sufficiently low temperature; the proof reduces all local charts at all depths to a finite list*. Version 1.1.0. Zenodo. https://doi.org/10.5281/zenodo.24981353. [Citation metadata](CITATION.cff)

Paper and documentation are licensed under CC BY 4.0; the build script and the programs under MIT or Apache-2.0, at your option. [Licensing details](RIGHTS.md)
