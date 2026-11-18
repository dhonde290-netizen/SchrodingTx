export type Guide = {
  id: string;
  sequence: string;
  strand: "+" | "−";
  position: number;
  efficiency: number;
  specificity: number;
  offTargets: number;
  exon: string;
  verdict: "Optimal" | "Review" | "High risk";
};

export const guides: [Guide, ...Guide[]] = [
  { id: "gRNA-01", sequence: "GAGCTGCTGGAGGAGGAGAA", strand: "+", position: 55249112, efficiency: 94, specificity: 97, offTargets: 1, exon: "Exon 2", verdict: "Optimal" },
  { id: "gRNA-02", sequence: "CTGCGTCTCTTGCCGGAATG", strand: "−", position: 55249168, efficiency: 91, specificity: 92, offTargets: 3, exon: "Exon 2", verdict: "Optimal" },
  { id: "gRNA-03", sequence: "AGGACCACTGATGGAGGTGC", strand: "+", position: 55249231, efficiency: 86, specificity: 88, offTargets: 5, exon: "Exon 3", verdict: "Review" },
  { id: "gRNA-04", sequence: "TTCCTTGTTGGCTTTCGGAG", strand: "−", position: 55249306, efficiency: 79, specificity: 95, offTargets: 2, exon: "Exon 3", verdict: "Review" },
  { id: "gRNA-05", sequence: "GGTGCATCGCTGGTAACATC", strand: "+", position: 55249482, efficiency: 82, specificity: 61, offTargets: 14, exon: "Exon 4", verdict: "High risk" },
];

export const recentProjects = [
  { name: "EGFR knockout study", gene: "EGFR · Homo sapiens", guides: 12, updated: "18 min ago", status: "Analysis ready" },
  { name: "PCSK9 base editing", gene: "PCSK9 · Homo sapiens", guides: 8, updated: "Yesterday", status: "Draft" },
  { name: "OsSWEET11 resistance", gene: "OsSWEET11 · Oryza sativa", guides: 15, updated: "4 days ago", status: "Exported" },
];

export const sequenceBlocks = [
  "ATGCGACCCT", "GGAGGACCGT", "CGCTTGGTGC", "ACCGCGACCT", "GCTGCAGAAC", "GAGCTGCTGG",
  "AGGAGGAGAA", "GGCGCCACAT", "CGTTCGGAAG", "CGCACGCTGC", "GCTGCGTCTC", "TTGCCGGAAT",
  "GTCAGGCTCT", "GGAGGAAAAG", "AAAGTTTGCC", "AAGGCACGAG", "TAACAAGCTC", "ACGCAGTTGG",
];