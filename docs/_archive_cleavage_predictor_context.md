# Team Context: The Cleavage & Outcome Predictor Model

This document serves as an introduction and deep technical overview of the **Cleavage Predictor Model** (often referred to in literature as a Repair Outcome Predictor). It is designed to bring team members up to speed on why this model was added to our PyTorch Inference architecture and how it functions.

## 1. Introduction: What is the Cleavage Predictor?

In the context of our AI-driven orchestration system, the **Cleavage Predictor Model** is a specialized machine learning model (hosted in our PyTorch cluster) that forecasts exactly *how* a cell will repair its DNA after a targeted cut is made.

While older algorithms only predict *if* a cut will happen (On-Target Efficiency) or if it will cut the wrong place (Off-Target Toxicity), the Cleavage Predictor answers a much more complex question: **"Once the DNA is successfully cut, what precise mutation will the cell's natural repair machinery create?"**

## 2. The Biological Problem (Why We Need It)

To understand the model's value, the team must understand a fundamental reality of CRISPR editing: **Cas9 does not edit DNA; it only cuts it.** The actual "edit" is performed by the cell's own emergency repair pathways—most commonly Non-Homologous End Joining (NHEJ) or Microhomology-Mediated End Joining (MMEJ).

* **The Old Assumption:** For a long time, scientists believed these cellular repair pathways were entirely random, resulting in unpredictable, chaotic insertions and deletions (indels).
* **The AI Breakthrough:** Recent machine learning research (most notably the *InDelphi* model published in *Nature*) proved that these repairs are **not random**. They are highly deterministic and strongly depend on the local DNA sequence surrounding the cut site.

Without a Cleavage Predictor, researchers must physically perform the edit in a lab and sequence the DNA to see what mutation occurred. With the Predictor, our autonomous agents can simulate the outcome mathematically before ever entering a wet lab.

## 3. Deep Overview: How the Model Works

From a software and machine learning perspective, here is how the model operates inside our pipeline:

### A. The Input
The `DesignAgent` identifies a potential target sequence and sends a payload to the PyTorch cluster via gRPC. The input is simply the 1D string of the target DNA sequence and the location of the PAM (the landing pad for the Cas9 enzyme).

### B. The Neural Network Architecture
The model is typically built using deep learning architectures (such as Convolutional Neural Networks or Transformer-based sequence models) that have been trained on massive, high-throughput empirical datasets.

* **Training Data:** The model was trained by feeding millions of real-world CRISPR cuts into cells, sequencing the results, and mapping the original sequence to the final mutation.
* **Feature Extraction:** The model analyzes the sequence for "microhomologies" (short, repeating patterns of DNA) near the cut site. If the model sees matching microhomologies on both sides of the cut, it mathematically predicts that the cell will glue those matching pieces together, resulting in a specific deletion.

### C. The Output (Probability Distribution)
Unlike a binary "Yes/No" classifier, the Cleavage Predictor outputs a probability distribution array. For example, for a single proposed edit, it might output:

* `+1 bp Insertion (A)`: 45% probability
* `-4 bp Deletion`: 30% probability
* `-1 bp Deletion`: 15% probability
* `Other`: 10% probability

The `SafetyAgent` can then parse this JSON/Tensor output. If the goal of the experiment is to cause a *frameshift mutation* (to knock out a diseased gene), the agent can verify that the most probable repairs (e.g., +1 or -4) successfully shift the reading frame.

## 4. Integration into Our Architecture

In our newly revised architecture, this model sits inside the **PyTorch Inference Cluster**.

1. **Orchestrator** assigns the task.
2. **DesignAgent** proposes 5 possible sequences.
3. **Triton/Ray Serve Model Gateway** batches these 5 sequences and hits the PyTorch models.
4. The **Cleavage Predictor** returns the exact repair profiles for all 5 sequences.
5. The **SafetyAgent** throws away the 3 sequences that result in biologically useless repairs, keeping only the 2 that guarantee the correct phenotypic outcome.

## 5. System Impact & ROI

For team members evaluating the ROI of maintaining this heavy PyTorch infrastructure:

* **Increased Accuracy:** It prevents the system from proposing guide RNAs that cut perfectly but repair harmlessly.
* **Cost Reduction:** It drastically reduces the number of wet-lab iterations required to find an edit that achieves the desired genetic phenotype.
* **End-to-End Autonomy:** It closes the loop. By linking this Outcome Predictor with our downstream `Protein_Folder` (AlphaFold), our system can autonomously verify the entire pipeline: from identifying the target, to predicting the exact mutation, to predicting the final folded 3D protein structure.
