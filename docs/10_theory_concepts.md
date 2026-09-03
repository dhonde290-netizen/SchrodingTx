# Quantum & Biological Machine Learning Theory

This document acts as a running glossary and theoretical foundation for the concepts we discuss regarding the hybrid quantum machine learning platform for early disease detection.

## 1. Feature Engineering & Preprocessing

### Biological Pathway Decomposition (Informed Dimensionality Reduction)
Instead of blindly running Principal Component Analysis (PCA) on 20,000 gene expressions, we group genes into functional pathways (e.g., DNA Repair, Cell Cycle) using KEGG/Reactome architectures. 

**Dynamic Qubit Provisioning Formula**:
$$n^* = \operatorname{clip}\left(\lceil \log_2(\text{Effective Dimensionality}) \rceil,\; 4,\; 14\right)$$
- **$n^*$**: The number of qubits to allocate.
- **$\text{Effective Dimensionality}$**: The number of principal components needed to explain 90% of the patient data variance.
- **$\lceil \dots \rceil$**: Rounding up to the next whole number.
- **$\operatorname{clip}(\dots, 4, 14)$**: Forcing the number of qubits to stay between 4 (minimum for accuracy) and 14 (maximum our local simulator can handle without crashing memory).

> **Explain Like I'm 5 (ELI5):** Imagine trying to listen to 20,000 people talking at once to find out who is sick; it’s way too loud! Instead, we group the people into small teams (like a "Repair Team" and a "Growth Team"). We just ask the team captain how their team is doing. This makes it much easier to listen.

### ClinVar Pathogenic Variant Bypass (Causal Preservation)
If a patient possesses a known, heavily documented severe mutation (e.g., `BRCA1 p.Glu1257Gln` tagged as "Likely Pathogenic" in ClinVar), we bypass the autoencoder entirely. 

**Bypass Formula**:
$$\theta_{\text{qubit}} = \theta_{\text{pathway\_score}} + \Delta\theta \quad \text{where } \Delta\theta = \frac{\pi}{2}$$
- **$\theta_{\text{qubit}}$**: The final rotation angle of the quantum bit.
- **$\theta_{\text{pathway\_score}}$**: The original angle based on the general pathway health.
- **$\frac{\pi}{2}$**: A 90-degree addition. This is a massive, un-ignorable rotation in quantum mechanics, effectively "hardwiring" the severe mutation into the computer.

> **ELI5:** Sometimes, one person in the crowd has a giant red flag saying "I KNOW WHAT'S WRONG!". Instead of putting them in a team, we pull them to the front of the line immediately so their important message isn't lost in the noise.

### Data Normalization for Quantum Stability
Quantum circuits are highly sensitive to unscaled inputs. A missing value or unscaled integer breaks the mathematical bounds of a quantum rotation gate. We use KNN Imputation, Winsorization, and Z-Score Normalization to prepare classical numbers.
> **ELI5:** Quantum computers are like very picky eaters. If you give them a number that is too big or too small, they get an upset tummy and stop working. So, we carefully chop up and clean all the numbers so they are the perfect bite-size for the computer to eat.

---

## 2. Quantum Feature Mapping & Encoding

### Epistasis & The ZZ-Feature Map
**Epistasis** occurs when the effect of one gene depends on the state of other genes. Our quantum models use the **ZZ-Feature Map** to naturally create entangled quantum cross-terms.

**ZZ-Feature Map Formula**:
$$U_{\Phi(x)} = \exp\!\left(i \sum_j x_j Z_j + i \sum_{j<k}(\pi - x_j)(\pi - x_k)Z_jZ_k\right)H^{\otimes n}$$
- **$U_{\Phi(x)}$**: The overall quantum circuit operation applied to our qubits.
- **$x_j, x_k$**: The values of gene $j$ and gene $k$ from our patient.
- **$Z_j, Z_k$**: The Pauli-Z matrices. When multiplied as $Z_jZ_k$, they physically entangle two qubits. 
- **$(\pi - x_j)(\pi - x_k)$**: This is the "cross-term." It mathematically forces the quantum computer to look at how gene $j$ and gene $k$ interact with each other at the exact same time, capturing the epistasis.

> **ELI5:** Imagine baking a cake. Flour by itself is fine, and sugar by itself is fine. But when you mix them, they become something entirely new! The ZZ-Feature Map is our computer's way of noticing that some genes only cause trouble when they are mixed together, just like ingredients in a recipe.

### Angle Embedding
Used for classical tabular/clinical data, Angle Embedding converts classical numbers directly into quantum rotation angles.

**Angle Embedding Formula**:
$$|\psi_0\rangle = \bigotimes_{j=1}^{n} R_y(\arctan(x_j))|0\rangle$$
- **$|\psi_0\rangle$**: The initial starting state of the quantum computer.
- **$x_j$**: The patient's clinical value (e.g., blood pressure).
- **$\arctan(x_j)$**: Squeezes any number into a safe range between $-\frac{\pi}{2}$ and $+\frac{\pi}{2}$.
- **$R_y$**: The "Y-axis Rotation Gate". It spins the qubit around by the exact angle calculated above.
- **$|0\rangle$**: The "blank slate" starting position of a qubit.

> **ELI5:** A quantum computer uses spinning compass needles to do math. Angle embedding is just us taking a doctor's number (like blood pressure) and spinning the compass needle to a specific angle to match that number.

---

## 3. Quantum Machine Learning Architectures

### Variational Quantum Classifier (VQC)
A Parameterized Quantum Circuit (PQC) trained to distinguish disease classes.

**VQC Prediction Formula**:
$$\hat{y} = \sigma\!\left(\sum_j w_j \langle Z_j \rangle + b\right)$$
- **$\hat{y}$**: The final disease probability (a number between 0 and 1, where 1 means 100% sick).
- **$\sigma$**: The sigmoid function (forces the answer to be between 0 and 1).
- **$\langle Z_j \rangle$**: The "Expectation Value" of qubit $j$. It's the average reading we get when we measure qubit $j$ over and over. It lands between -1 and +1.
- **$w_j, b$**: Classical weights and bias. Just regular machine learning numbers that help balance out the final decision.

> **ELI5:** This is like a robot brain made out of quantum physics. We show it pictures of healthy cells and sick cells, and we turn little knobs on the robot until it learns how to tell the difference perfectly.

### Quantum Support Vector Machine (QSVM)
Computes a similarity matrix between patient pairs using quantum state fidelity. 

**QSVM Kernel Formula**:
$$K(x_i, x_j) = |\langle \phi(x_i) | \phi(x_j) \rangle|^2$$
- **$K(x_i, x_j)$**: The similarity score (Kernel) between patient $i$ and patient $j$.
- **$|\phi(x_i)\rangle$**: The quantum state of patient $i$.
- **$|\phi(x_j)\rangle$**: The quantum state of patient $j$.
- **$|\langle \dots | \dots \rangle|^2$**: The "Fidelity" or quantum overlap. It measures the exact probability that patient $i$'s quantum state is identical to patient $j$'s. 1.0 means identical, 0.0 means completely different.

> **ELI5:** Imagine sorting a giant pile of mixed-up socks on a flat table. It's hard! The QSVM throws all the socks high into the air in a magical 3D room where all the matching socks naturally float together, making it super easy to sort them.

---

## 4. Evaluation & Interpretability

### Quantum Confidence ($C_q$)
A physically grounded safety mechanism to prevent blind guessing.

**Quantum Confidence Formula**:
$$C_q = \operatorname{Tr}(\rho^2) \times |\langle Z \rangle|$$
- **$C_q$**: The final confidence score. If it drops below 0.85, the system asks a human for help.
- **$\operatorname{Tr}(\rho^2)$**: "State Purity". If the quantum computer gets hot or noisy, this number drops from 1.0 down to a messy fraction, warning us the data is corrupted.
- **$|\langle Z \rangle|$**: "Observable Certainty". If the qubit is stuck in a 50/50 superposition (perfectly confused), this number is 0. If it knows the answer for sure, it is 1.

> **ELI5:** This is the computer raising its hand and saying "I'm not sure!" If the computer is confused or the picture is too blurry, it won't make a dangerous guess. Instead, it asks a human doctor for help.

### Parameter-Shift Rule & Q-XAI
Provides exact analytical gradients to explain *why* the circuit made a specific prediction.

**Parameter-Shift Formula**:
$$\frac{\partial \langle Z \rangle}{\partial \theta_k} = \frac{\langle Z(\theta_k + \frac{\pi}{2}) \rangle - \langle Z(\theta_k - \frac{\pi}{2}) \rangle}{2}$$
- **$\frac{\partial \langle Z \rangle}{\partial \theta_k}$**: The "Gradient". It tells us exactly how much changing feature $k$ (like a specific gene) changes the final cancer prediction.
- **$\langle Z(\theta_k + \frac{\pi}{2}) \rangle$**: The prediction if we artificially push the gene's value UP by 90 degrees.
- **$\langle Z(\theta_k - \frac{\pi}{2}) \rangle$**: The prediction if we artificially push the gene's value DOWN by 90 degrees.
- Dividing by 2 gives the exact, mathematically perfect influence of that single gene. No guessing required!

> **ELI5:** When the computer tells us someone is sick, we want to know *why*. The Parameter-Shift rule is like a magical magnifying glass that lets us ask the computer, "Which exact puzzle piece made you think that?" so we can show the doctor exactly what is wrong.

---

## 5. Quantum Chemistry for gRNA Ranking (Node 7 — Therapeutic Engine)

The therapeutic engine uses quantum computation for a fundamentally different purpose than the diagnostic pipeline: **molecular energy estimation** for guide RNA (gRNA) thermodynamic ranking.

### Why VQE for Binding Energy?

Classical force-field methods (e.g., MM/GBSA) estimate ΔG binding energy using empirical parameters that struggle with charged backbone atoms of RNA–DNA hybrids. The **Variational Quantum Eigensolver (VQE)** computes the ground-state energy of the gRNA–DNA interaction Hamiltonian from first principles using the electronic Schrödinger equation:

$$E_{\text{binding}} = \langle \psi(\boldsymbol{\theta}) | H_{\text{mol}} | \psi(\boldsymbol{\theta}) \rangle$$

- **$H_{\text{mol}}$**: The molecular Hamiltonian of the gRNA–DNA base-pair fragment (encoded as a sum of Pauli operators via Jordan–Wigner transformation).
- **$|\psi(\boldsymbol{\theta})\rangle$**: A parameterized ansatz state (e.g., UCCSD) prepared on the quantum circuit.
- **$\boldsymbol{\theta}^*$**: Optimized via COBYLA to minimize $E$, giving the true ground-state binding energy $E_0 = \Delta G$.

A more negative ΔG indicates a more thermodynamically stable gRNA–target bond — a superior candidate for clinical use.

### Frozen-Core Fragment Decomposition (Why 6–10 Qubits Suffice)

A full KRAS exon 2 sequence would require thousands of qubits. We apply **frozen-core fragment decomposition**: only the active electrons within a 4–6 base-pair window around the PAM site are treated quantum mechanically; core electrons are frozen classically. This reduces the active orbital space to 6–10 spin-orbitals → 6–10 qubits.

$$n_{\text{qubits}} = 2 \times n_{\text{active orbitals}} \quad (\text{spin-up} + \text{spin-down})$$

This makes a previously intractable problem feasible on NISQ hardware.

### Neural Surrogate: Offline VQE → Online < 2ms MLP Inference

Running VQE per candidate during a clinical session (30–60s) is too slow for real-time use. We use a **Neural Surrogate** pattern:

1. **Offline training** (once, on a server): Run VQE on 500 COSMIC oncogene hotspot fragments + 100 ClinVar variants + 100 random gRNA sequences. Compute ground-state $E_0 = \Delta G$ for each.
2. **Offline supervised learning**: Train a tiny MLP (`surrogate_model.pt`, 50KB) to predict $\Delta G$ from 8 biophysical features (GC content, melting temperature $T_m$, PAM type, PAM position, seed region stability, strand orientation, spacer length, off-target score).
3. **Online inference (< 2ms)**: During the clinical session, the surrogate MLP replaces VQE for Tier 1 instant ranking.
4. **Tier 3 deep analysis (optional, 30–60s)**: If the clinician clicks "🔬 Deep Quantum Analysis", actual VQE is run on-demand via `pennylane-lightning` C++ AVX-512. Results re-rank candidates with true ΔG values.

$$\hat{\Delta G}_{\text{surrogate}}(x) \approx \Delta G_{\text{VQE}}(x) \quad \text{with } R^2 > 0.90 \text{ on held-out fragments}$$

### Quantum Kernel Ranker (QSVM for gRNA Similarity)

The same **ZZ-Feature Map** used in the diagnostic QSVM (Section 2 above) is re-applied in the therapeutic engine — now with **gRNA biophysical features** instead of patient biomarkers. The kernel computes fidelity between each candidate and K=500 **experimentally validated** reference gRNAs (Doench 2016 CRISPR screen + Hart 2015 + ClinVar therapeutic records):

$$K_{\text{gRNA}}(c_i, r_j) = |\langle \phi(c_i) | \phi(r_j) \rangle|^2$$

- **$c_i$**: Biophysical feature vector of candidate gRNA $i$.
- **$r_j$**: Feature vector of reference gRNA $j$ (known high-efficacy, clinically validated).
- The candidate is ranked by its maximum kernel similarity to any reference: $\text{score}_i = \max_j K(c_i, r_j)$.
- Complexity: **O(N×K)** where N = number of candidates (~50), K = 500 references. Not O(N²).

> **ELI5:** Instead of comparing every candidate guide RNA to every other candidate (which gets slow fast), we compare each candidate to a "hall of fame" list of 500 guide RNAs that are already proven to work. The one that looks most like a proven winner gets the highest score.

### QAOA for Dual-gRNA Co-Optimisation (Tier 2)

When `nuclease_mode = "combo"`, two nucleases (SpCas9 + SaCas9) are co-deployed for large exon deletion. Selecting the *pair* of gRNAs that maximises combined efficiency while minimising overlap is a **combinatorial optimisation problem** — a natural fit for the **Quantum Approximate Optimisation Algorithm (QAOA)**:

$$|\gamma, \beta\rangle = U_B(\beta_p) U_C(\gamma_p) \cdots U_B(\beta_1) U_C(\gamma_1) |+\rangle^{\otimes n}$$

- **$U_C$**: Cost operator encoding the gRNA pair compatibility + efficiency objective.
- **$U_B$**: Mixing operator for QAOA state transitions.
- **Output**: The bit-string with maximum expectation value encodes the optimal SpCas9 index + SaCas9 index.
- **Classical fallback**: If QAOA does not converge (depth p=1, 4 rounds), greedy pair selection is used.

> See **Doc 12** for the complete technical specification of all 3 tiers and 9 biological gap fixes.
> See **Doc 14** for the `EDI-CRISPR-Therapeutic` repo structure where this pipeline is implemented.
