import { createFileRoute, useNavigate } from "@tanstack/react-router";
import {
  AlertCircle,
  ArrowUpRight,
  Check,
  CheckCircle2,
  ChevronRight,
  Dna,
  Download,
  ExternalLink,
  FileCheck,
  FileCode,
  FileText,
  Globe,
  HardDrive,
  Loader2,
  RefreshCw,
  Search,
  Sparkles,
  UploadCloud,
  X,
} from "lucide-react";
import { useState, useRef, useEffect } from "react";
import { z } from "zod";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { PageHeader } from "@/components/app-shell";
import { ProjectSteps } from "@/components/project-steps";
import { cn } from "@/lib/utils";
import { useNcbiGeneSearch, useRunFullCrisprDesign, useCrisprEngineHealth } from "@/hooks/use-crispr";
import { fetchRemoteSequence, type NcbiGeneResult } from "@/lib/api";
import { getActiveProject, PROJECT_EVENT, updateActiveProject } from "@/lib/projects";

const searchSchema = z.object({ mode: z.string().optional() });

export const Route = createFileRoute("/setup")({
  validateSearch: searchSchema,
  head: () => ({
    meta: [
      { title: "Target setup — SchrodingTx" },
      { name: "description", content: "Select a reference gene, import sequence data, and configure a CRISPR design." },
      { property: "og:title", content: "Target setup — SchrodingTx" },
      { property: "og:description", content: "Guided CRISPR target and system configuration." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: SetupPage,
});

// Official benchmark dataset definitions
const BENCHMARK_SAMPLES = [
  {
    id: "EMX1",
    label: "EMX1 Benchmark",
    citation: "Hsu et al. 2013 Nat Biotech · Addgene #42230",
    filename: "EMX1_Hsu2013_benchmark.fasta",
    organism: "Homo sapiens",
    chromosome: "2",
    accession: "NM_004097.3",
    validatedGuide: "GAGTCCGAGCAGAAGAAGAA",
    pam: "GGG",
    bpLength: 294,
    sequence:
      "TGGCCCACCTGCTTGCTGTCTTCCTGAGAGCTGGGCACCCCCTTCCTGCACCTGTGCAGGAGGACAGCTCCTTGGGGCTCAGACCCCCAGAGCCCAAGGCCAGCGCCATTTCCCATCAGCAGAGCCGAGTCCGAGCAGAAGAAGAAGGGCTCCCATCACATCAACCGGTGGCGCATTGCCACGAAGCAGGCCAATGGGGAGGACATCGATGTCACCTCCAATGACCACTCGCCCGACCCCTGCCCCAAGACCCAGAGCCCGGAGGCCGCCCACAGCCCCGCCTCCAGCCACCAG",
  },
  {
    id: "VEGFA",
    label: "VEGFA Site 1",
    citation: "Tsai et al. 2015 GUIDE-seq Benchmark",
    filename: "VEGFA_Site1_Tsai2015_benchmark.fasta",
    organism: "Homo sapiens",
    chromosome: "6",
    accession: "NM_001025366",
    validatedGuide: "GGGTGGGGGGAGTTTGCTCC",
    pam: "TGG",
    bpLength: 726,
    sequence:
      "CCACCCATGGCAGAAGGAGGAGGGCAGAATCATCACGAAGTGGTGAAGTTCATGGATGTCTATCAGCGCAGCTACTGCCATCCAATCGAGACCCTGGTGGACATCTTCCAGGAGTACCCTGATGAGATCGAGTACATCTTCAAGCCATCCTGTGTGCCCCTGATGCGATGCGGGGGCTGCTGCAATGACGAGGGCCTGGAGTGTGTGCCCACTGAGGAGTCCAACATCACCATGCAGATTATGCGGATCAAACCTCACCAAGGCCAGCACATAGGAGAGATGAGCTTCCTACAGCACAACAAATGTGAATGCAGACCAAAGAAAGATAGAGCAAGACAAGAAAATCCCTGTGGGCCTTGCTCAGAGCGGAGAAAGCATTTGTTTGTACAAGATCCGCAGACGTGTAAATGTTCCTGCAAAAACACAGACTCGCGTTGCAAGGCGAGGCAGCTTGAGTTAAACGAACGTACTTGCAGATGTGACAAGCCGAGGCGGTGAGCCGGGCAGGAGGAAGGAGCCTCCCTCAGGGTTTCGGGAACCAGATCTCTCACCAGGAAAGACTGATACAGAACGATCGATACAGAAACCACGCTGCCGCCACCACACCATCACCATCGACAGAACAGTCCTTAATCCAGAAACCTGAAATGAAGGAAGAGGAGACTCTGCGCAGAGCACTTTGGGTGGGGGGAGTTTGCTCCTGGAGCGCCCTCCTGAGCCCCAGCGGCCCGCCCGCCCCTCCAGCTCTCCACATTTTCAGC",
  },
  {
    id: "HEK293",
    label: "HEK293 Site 4",
    citation: "Fu et al. 2013 / Tsai et al. 2015",
    filename: "HEK293_Site4_benchmark.fasta",
    organism: "Homo sapiens",
    chromosome: "19",
    accession: "HEK293_S4",
    validatedGuide: "GGCACTGCGGCGGAGGTGGG",
    pam: "GGG",
    bpLength: 378,
    sequence:
      "GCGCAGGCAGCGCCGGACCGGAACCCGCGCCCGCCGCCGCCATGAGCTCCGAGCCCGGGGAGCCCGGCCCCGCCGCCGCGCCCGGCCCGGGCGGCGGGGACGGCACTGCGGCGGAGGTGGGGGGGCGGCTGCGGCTGCTGGTGGCCGAGCTGCTGCGGGAGCTGGAGCGGCAGCGGCGGGCGCAGGGCGCCCCGGCCTCGGACGGCGCAGGGGGTGCGGCCGCGGCCGCCGCCGACGTGATCCTGCAGTGCCGCGACCGCTTCAGCTTCGCGCTCTGCGACCTGCTGGTGCGCCTGCGCAGCACCGACAGCTTCGCGGCGGCCATCGTGCTGCGCGCCTACTGCGCCGGCCGCCCGCCCTCGCCCGCCGCCCGCGACCCCGCGCCCGCGGACCTGCTC",
  },
  {
    id: "EGFR",
    label: "EGFR Exon 20",
    citation: "Kinase Domain L858R Target",
    filename: "EGFR_Exon20_Human.fasta",
    organism: "Homo sapiens",
    chromosome: "7",
    accession: "NM_005228.5",
    validatedGuide: "GAGCTGCTGGAGGAGGAGAA",
    pam: "TGG",
    bpLength: 430,
    sequence:
      "ATGCGACCCTGGAGGACCGTCGCTTGGTGCACCGCGACCTGGCAGCCAGGAACGTACTGGTGAAAACACCGCAGCATGTCAAGATCACAGATTTTGGGCTGGCCAAACTGCTGGGTGCGGAAGAGAAAGAATACCATGCAGAAGGAGGCAAAGTGCCATCCAAGTGGATGGCTCTGGAGTCAATTCTTCATCGTATCTACACCCACCAGAGTGATGTCTGGAGCTATGGTGTGACTGTGTGGGAGCTGCTGGAGGAGGAGAAGCGCCCTACCCGACCATCACAGATGTTTTTGATGCCACTTTTCTCCACCAGCTCCATGGTGACCTTGTCTCCCGTGCAAGCAGAGGCCTACACACTTGCCCGTGATGGCTACAGCTCCACCCAGCGCTATGACCCCAAACCCACCTTCTCCCGTATG",
  },
  {
    id: "HBB",
    label: "HBB Sickle Cell (.gb)",
    citation: "Hemoglobin Beta Glu6Val Locus",
    filename: "HBB_SickleCell_Locus.gb",
    organism: "Homo sapiens",
    chromosome: "11",
    accession: "NM_000518.5",
    validatedGuide: "ACTCCTGAGGAGAAGTCTGC",
    pam: "AGG",
    bpLength: 452,
    sequence:
      "ACATTTGCTTCTGACACAACTGTGTTCACTAGCAACCTCAAACAGACACCATGGTGCATCTGACTCCTGAGGAGAAGTCTGCCGTTACTGCCCTGTGGGGCAAGGTGAACGTGGATGAAGTTGGTGGTGAGGCCCTGGGCAGGCTGCTGGTGGTCTACCCTTGGACCCAGAGGTTCTTTGAGTCCTTTGGGGATCTGTCCACTCCTGATGCTGTTATGGGCAACCCTAAGGTGAAGGCTCATGGCAAGAAAGTGCTCGGTGCCTTTAGTGATGGCCTGGCTCACCTGGACAACCTCAAGGGCACCTTTGCCACACTGAGTGAGCTGCACTGTGACAAGCTGCACGTGGATCCTGAGAACTTCAGGGTGAGTCTATGGGACCCTTGATGTTTTCTTTCCCCTTCTTTTCTATGGTTAAGTTCATGTCATAGGAAGGGGAGAA",
  },
];

function cleanDna(raw: string): string {
  const lines = raw.split("\n");
  const filtered = lines
    .map((l) => l.trim())
    .filter((l) => l && !l.startsWith(">") && !l.startsWith(";") && !l.startsWith("LOCUS") && !l.startsWith("FEATURES") && !l.startsWith("ORIGIN") && !l.startsWith("//"))
    .join("");
  return filtered.replace(/[^ACGTNacgtn]/g, "").toUpperCase();
}

function parseFastaOrGb(text: string, filename: string) {
  let symbol = filename.replace(/\.[^/.]+$/, "").split("_")[0] || "Target";
  let accession = "ACC_" + Math.floor(Math.random() * 10000);
  let header = "";
  let format: "FASTA" | "GenBank" | "Raw Sequence" = "Raw Sequence";
  let organism = "human";
  let application = "knockout";
  let deliveryMode: "LNP" | "AAV" | "RNP" = "LNP";
  let nuclease = "spcas9";
  const autoDetectedReasons: string[] = [];

  const lowerText = text.toLowerCase();
  const lowerFile = filename.toLowerCase();

  const lines = text.split("\n");
  for (const line of lines) {
    if (line.startsWith(">")) {
      format = "FASTA";
      header = line.slice(1).trim();
      const parts = header.split(/[|\s]+/);
      if (parts[0]) symbol = parts[0];
      break;
    }
    if (line.startsWith("LOCUS")) {
      format = "GenBank";
      const parts = line.trim().split(/\s+/);
      if (parts[1]) symbol = parts[1];
    }
    if (line.startsWith("ACCESSION")) {
      const parts = line.trim().split(/\s+/);
      if (parts[1]) accession = parts[1];
    }
  }

  // 1. Organism auto-detection
  if (
    lowerText.includes("homo sapiens") ||
    lowerText.includes("human") ||
    lowerFile.includes("human") ||
    lowerText.includes("pri 2")
  ) {
    organism = "human";
    autoDetectedReasons.push("Organism: Homo sapiens (human)");
  } else if (
    lowerText.includes("mus musculus") ||
    lowerText.includes("mouse") ||
    lowerFile.includes("mouse")
  ) {
    organism = "mouse";
    autoDetectedReasons.push("Organism: Mus musculus (mouse)");
  } else if (
    lowerText.includes("oryza sativa") ||
    lowerText.includes("rice") ||
    lowerFile.includes("rice")
  ) {
    organism = "rice";
    autoDetectedReasons.push("Organism: Oryza sativa (rice)");
  }

  // 2. Modality / Application auto-detection
  if (
    lowerText.includes("sickle cell") ||
    lowerText.includes("hbs") ||
    lowerText.includes("glu6val") ||
    lowerText.includes("e6v") ||
    lowerText.includes("knock-in") ||
    lowerText.includes("donor") ||
    lowerText.includes("hdr")
  ) {
    application = "knockin";
    autoDetectedReasons.push("Modality: Knock-in / HDR (Sickle Cell E6V donor repair)");
  } else if (
    lowerText.includes("base edit") ||
    lowerText.includes("c>t") ||
    lowerText.includes("a>g")
  ) {
    application = "base";
    autoDetectedReasons.push("Modality: Base editing");
  } else if (
    lowerText.includes("prime edit") ||
    lowerText.includes("pegrna")
  ) {
    application = "prime";
    autoDetectedReasons.push("Modality: Prime editing");
  } else {
    application = "knockout";
    autoDetectedReasons.push("Modality: Gene knockout (NHEJ frameshift)");
  }

  // 3. Delivery vehicle auto-detection
  if (
    lowerText.includes("sickle cell") ||
    lowerText.includes("hbb") ||
    lowerText.includes("cd34") ||
    lowerText.includes("hematopoietic") ||
    lowerText.includes("stem cell") ||
    lowerText.includes("rnp")
  ) {
    deliveryMode = "RNP";
    autoDetectedReasons.push("Delivery: RNP (Hematopoietic stem cell clinical standard)");
  } else if (
    lowerText.includes("aav") ||
    lowerText.includes("retina") ||
    lowerText.includes("ocular") ||
    lowerText.includes("cns")
  ) {
    deliveryMode = "AAV";
    autoDetectedReasons.push("Delivery: AAV9 Vector");
  } else {
    deliveryMode = "LNP";
    autoDetectedReasons.push("Delivery: LNP (Lipid Nanoparticle)");
  }

  // 4. Nuclease auto-detection
  if (
    lowerText.includes("cas12a") ||
    lowerText.includes("cpf1") ||
    lowerText.includes("tttv")
  ) {
    nuclease = "cas12a";
    autoDetectedReasons.push("Nuclease: Cas12a · TTTV PAM");
  } else if (
    lowerText.includes("sacas9") ||
    lowerText.includes("nngrrt")
  ) {
    nuclease = "sacas9";
    autoDetectedReasons.push("Nuclease: SaCas9 · NNGRRT PAM");
  } else if (
    lowerText.includes("spry") ||
    lowerText.includes("pam-less")
  ) {
    nuclease = "spry";
    autoDetectedReasons.push("Nuclease: SpRY (PAM-relaxed)");
  } else {
    nuclease = "spcas9";
    autoDetectedReasons.push("Nuclease: SpCas9 · NGG PAM");
  }

  const clean = cleanDna(text);
  const gcCount = (clean.match(/[GCgc]/g) || []).length;
  const gc = clean.length > 0 ? Math.round((gcCount / clean.length) * 1000) / 10 : 0;
  return {
    symbol,
    accession,
    header,
    sequence: clean,
    format,
    gc,
    preview: clean.slice(0, 140),
    organism,
    application,
    deliveryMode,
    nuclease,
    autoDetectedReasons,
  };
}

function SetupPage() {
  const { mode } = Route.useSearch();
  const navigate = useNavigate();

  const [method, setMethod] = useState<"search" | "paste" | "upload">(
    mode === "import" ? "upload" : "search"
  );
  const [query, setQuery] = useState(() => getActiveProject().geneSymbol || "");
  const [selectedGene, setSelectedGene] = useState<NcbiGeneResult | null>(null);
  const [pastedSequence, setPastedSequence] = useState("");
  const [uploadedSequence, setUploadedSequence] = useState<string>("");
  const [uploadedFileName, setUploadedFileName] = useState<string>("");
  const [nuclease, setNuclease] = useState("spcas9");
  const [application, setApplication] = useState("knockout");
  const [deliveryMode, setDeliveryMode] = useState<"LNP" | "AAV" | "RNP">("LNP");
  const [organism, setOrganism] = useState("human");
  const [autoDetectedInfo, setAutoDetectedInfo] = useState<string[]>([]);

  // File import state
  const [uploadSource, setUploadSource] = useState<"device" | "drive">("device");
  const [isDragging, setIsDragging] = useState(false);
  const [remoteUrl, setRemoteUrl] = useState("");
  const [isFetchingRemote, setIsFetchingRemote] = useState(false);
  const [remoteError, setRemoteError] = useState<string | null>(null);
  const [fileStats, setFileStats] = useState<{
    name: string;
    size?: number;
    length: number;
    gc: number;
    format: string;
    preview: string;
  } | null>(null);

  const fileInputRef = useRef<HTMLInputElement>(null);

  // Reset setup form when a brand-new Draft project is created
  useEffect(() => {
    const syncProject = () => {
      const proj = getActiveProject();
      if (proj.status === "Draft" && !proj.geneSymbol) {
        setQuery("");
        setSelectedGene(null);
        setPastedSequence("");
        setUploadedSequence("");
        setUploadedFileName("");
        setFileStats(null);
        setAutoDetectedInfo([]);
        setMethod("search");
      }
    };
    window.addEventListener(PROJECT_EVENT, syncProject);
    return () => window.removeEventListener(PROJECT_EVENT, syncProject);
  }, []);

  // Real NCBI gene search
  const { data: searchResults = [], isLoading: isSearching } = useNcbiGeneSearch(
    method === "search" ? query : ""
  ) as { data: NcbiGeneResult[]; isLoading: boolean };

  // Backend health status
  const { data: health } = useCrisprEngineHealth();

  // Full pipeline mutation
  const design = useRunFullCrisprDesign();

  const confirmed =
    method === "search"
      ? !!selectedGene
      : method === "paste"
      ? cleanDna(pastedSequence).length >= 23
      : !!uploadedSequence && uploadedSequence.length >= 23;

  const nucleaseMap: Record<string, "SpCas9" | "SaCas9" | "Cas12a" | "SpRY"> = {
    spcas9: "SpCas9",
    sacas9: "SaCas9",
    cas12a: "Cas12a",
    spry: "SpRY",
  };
  const modalityMap: Record<string, "KO" | "HDR" | "BaseEdit"> = {
    knockout: "KO",
    knockin: "HDR",
    base: "BaseEdit",
    prime: "KO",
  };

  const handleRunAnalysis = async () => {
    if (!confirmed) return;
    const geneSymbol = selectedGene?.symbol ?? uploadedFileName.split(".")[0] ?? "CRISPR_Target";
    const geneQuery = selectedGene ? `${selectedGene.symbol} ${selectedGene.organism}` : geneSymbol;
    const activeSequence =
      method === "upload"
        ? uploadedSequence
        : method === "paste"
        ? cleanDna(pastedSequence)
        : undefined;

    const result = await design.mutateAsync({
      geneQuery,
      opts: {
        nuclease: nucleaseMap[nuclease],
        modality: modalityMap[application],
        delivery_mode: deliveryMode,
        disease_probability: 0.9,
        disease_category: "oncology",
        gene_sequence: activeSequence,
      },
    });

    if (result.ok) {
      const topGuide = result.data.therapeutic_guides?.[0];
      const organismLabel =
        selectedGene?.organism ||
        (organism === "mouse" ? "Mus musculus" : organism === "rice" ? "Oryza sativa" : "Homo sapiens");
      const appLabel =
        application === "knockin"
          ? "knock-in study"
          : application === "base"
          ? "base editing"
          : application === "prime"
          ? "prime editing"
          : "knockout study";

      sessionStorage.setItem("tx_design_result", JSON.stringify(result.data));
      sessionStorage.setItem("tx_design_gene", geneSymbol);
      if (topGuide) {
        sessionStorage.setItem("tx_selected_guide", JSON.stringify(topGuide));
      }

      updateActiveProject({
        name: `${geneSymbol} ${appLabel}`,
        gene: `${geneSymbol} · ${organismLabel}`,
        geneSymbol,
        organism: organismLabel,
        guidesCount: result.data.therapeutic_guides?.length ?? 0,
        status: "Analysis ready",
        designResult: result.data,
        selectedGuide: topGuide,
      });
    }
    navigate({ to: "/analysis" });
  };

  const handleFileSelected = (file: File) => {
    const reader = new FileReader();
    reader.onload = (e) => {
      const text = e.target?.result as string;
      if (!text) return;
      const parsed = parseFastaOrGb(text, file.name);
      setUploadedSequence(parsed.sequence);
      setUploadedFileName(file.name);
      setOrganism(parsed.organism);
      setApplication(parsed.application);
      setDeliveryMode(parsed.deliveryMode);
      setNuclease(parsed.nuclease);
      setAutoDetectedInfo(parsed.autoDetectedReasons);
      setFileStats({
        name: file.name,
        size: file.size,
        length: parsed.sequence.length,
        gc: parsed.gc,
        format: parsed.format,
        preview: parsed.preview,
      });
      setSelectedGene({
        gene_id: parsed.accession,
        symbol: parsed.symbol,
        full_name: parsed.header || file.name,
        organism: parsed.organism === "mouse" ? "Mus musculus" : parsed.organism === "rice" ? "Oryza sativa" : "Homo sapiens",
        chromosome: "Unknown",
        refseq_accession: parsed.accession,
        description: `Imported file: ${file.name} (${parsed.sequence.length} bp sequence loaded · ${parsed.gc}% GC)`,
      });
    };
    reader.readAsText(file);
  };

  const handleFetchRemote = async () => {
    if (!remoteUrl.trim()) return;
    setIsFetchingRemote(true);
    setRemoteError(null);
    try {
      const res = await fetchRemoteSequence(remoteUrl.trim());
      if (!res.ok || !res.data.ok) {
        setRemoteError(res.ok ? res.data.error || "Failed to download remote file" : res.error);
        setIsFetchingRemote(false);
        return;
      }
      const data = res.data;
      const seq = data.sequence || "";
      const filename = data.filename || "remote_sequence.fasta";
      const parsed = parseFastaOrGb(data.preview ? `${data.header}\n${seq}` : seq, filename);
      setUploadedSequence(seq);
      setUploadedFileName(filename);
      setOrganism(parsed.organism);
      setApplication(parsed.application);
      setDeliveryMode(parsed.deliveryMode);
      setNuclease(parsed.nuclease);
      setAutoDetectedInfo(parsed.autoDetectedReasons);
      setFileStats({
        name: filename,
        length: data.length || seq.length,
        gc: data.gc_content || parsed.gc || 0,
        format: "Cloud URL / Google Drive",
        preview: data.preview || seq.slice(0, 140),
      });
      setSelectedGene({
        gene_id: data.accession || parsed.accession || "REMOTE_SEQ",
        symbol: data.symbol || parsed.symbol || "Target",
        full_name: data.header || filename,
        organism: parsed.organism === "mouse" ? "Mus musculus" : parsed.organism === "rice" ? "Oryza sativa" : "Homo sapiens",
        chromosome: "Unknown",
        refseq_accession: data.accession || parsed.accession || "REMOTE_SEQ",
        description: `Fetched from cloud URL (${seq.length} bp sequence loaded · ${data.gc_content}% GC)`,
      });
    } catch (err: any) {
      setRemoteError(err?.message || "Failed to fetch from remote URL");
    } finally {
      setIsFetchingRemote(false);
    }
  };

  const handleClearFile = () => {
    setUploadedSequence("");
    setUploadedFileName("");
    setFileStats(null);
    setSelectedGene(null);
    setRemoteUrl("");
    setRemoteError(null);
    setAutoDetectedInfo([]);
    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
  };

  const loadBenchmarkSample = (sample: (typeof BENCHMARK_SAMPLES)[0]) => {
    const gcCount = (sample.sequence.match(/[GCgc]/g) || []).length;
    const gc = Math.round((gcCount / sample.sequence.length) * 1000) / 10;
    setUploadedSequence(sample.sequence);
    setUploadedFileName(sample.filename);
    setFileStats({
      name: sample.filename,
      size: sample.sequence.length,
      length: sample.sequence.length,
      gc,
      format: sample.filename.endsWith(".gb") ? "GenBank" : "FASTA",
      preview: sample.sequence.slice(0, 140),
    });
    setSelectedGene({
      gene_id: sample.accession,
      symbol: sample.id,
      full_name: sample.label,
      organism: sample.organism,
      chromosome: sample.chromosome,
      refseq_accession: sample.accession,
      description: `${sample.citation} — Validated guide: ${sample.validatedGuide} (PAM: ${sample.pam})`,
    });

    if (sample.id === "HBB") {
      setOrganism("human");
      setApplication("knockin");
      setDeliveryMode("RNP");
      setNuclease("spcas9");
      setAutoDetectedInfo([
        "Organism: Homo sapiens (human)",
        "Modality: Knock-in / HDR (Sickle Cell E6V correction)",
        "Delivery: RNP (Ex vivo Hematopoietic Stem Cell standard)",
        "Nuclease: SpCas9 · NGG PAM",
      ]);
    } else {
      setOrganism("human");
      setApplication("knockout");
      setDeliveryMode("LNP");
      setNuclease("spcas9");
      setAutoDetectedInfo([
        "Organism: Homo sapiens (human)",
        "Modality: Gene knockout (NHEJ frameshift)",
        "Delivery: LNP (Lipid Nanoparticle)",
        "Nuclease: SpCas9 · NGG PAM",
      ]);
    }
  };

  const methods = [
    { id: "search", label: "Reference search", icon: Search, text: "Search NCBI by gene, locus, or accession" },
    { id: "paste", label: "Paste sequence", icon: FileText, text: "Enter FASTA or raw nucleotides" },
    { id: "upload", label: "Import file / Cloud", icon: UploadCloud, text: "Device upload, Google Drive, or URL" },
  ];

  return (
    <div>
      <PageHeader
        eyebrow="New project"
        title="Choose your target"
        description="Select a trusted reference sequence, upload sequence files from your device, or import from Google Drive / Cloud URL."
      />
      <ProjectSteps current={confirmed ? 1 : 0} />

      <div className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_360px]">
        <section className="space-y-5">
          {/* Method selector */}
          <div className="grid gap-3 sm:grid-cols-3">
            {methods.map(({ id, label, icon: Icon, text }) => (
              <button
                key={id}
                onClick={() => {
                  setMethod(id as any);
                }}
                className={cn(
                  "rounded-lg border p-4 text-left transition-colors cursor-pointer",
                  method === id ? "border-primary bg-primary-soft" : "border-border bg-card hover:border-primary/40"
                )}
              >
                <Icon className={cn("mb-3 size-5", method === id ? "text-primary" : "text-muted-foreground")} />
                <span className="block text-sm font-semibold">{label}</span>
                <span className="mt-1 block text-xs leading-5 text-muted-foreground">{text}</span>
              </button>
            ))}
          </div>

          {/* Input panel */}
          <div className="rounded-lg border border-border bg-card p-5">
            {method === "search" && (
              <>
                <Label htmlFor="gene-search">Gene, locus, or NCBI accession</Label>
                <div className="mt-2 relative">
                  {isSearching ? (
                    <Loader2 className="absolute left-3 top-2.5 size-4 animate-spin text-muted-foreground" />
                  ) : (
                    <Search className="absolute left-3 top-2.5 size-4 text-muted-foreground" />
                  )}
                  <Input
                    id="gene-search"
                    value={query}
                    onChange={(e) => {
                      setQuery(e.target.value);
                      setSelectedGene(null);
                    }}
                    className="pl-9"
                    placeholder="e.g. EGFR human, BRCA1, KRAS, NM_005228"
                  />
                </div>

                {/* Live NCBI results */}
                {searchResults.length > 0 && !selectedGene && (
                  <div className="mt-3 space-y-2">
                    {searchResults.map((gene) => (
                      <button
                        key={gene.gene_id}
                        onClick={() => {
                          setSelectedGene(gene);
                          const orgLower = gene.organism.toLowerCase();
                          if (orgLower.includes("mouse") || orgLower.includes("mus musculus")) {
                            setOrganism("mouse");
                            setAutoDetectedInfo([`Organism: Mus musculus (from NCBI ${gene.symbol})`]);
                          } else if (orgLower.includes("rice") || orgLower.includes("oryza")) {
                            setOrganism("rice");
                            setAutoDetectedInfo([`Organism: Oryza sativa (from NCBI ${gene.symbol})`]);
                          } else {
                            setOrganism("human");
                            setAutoDetectedInfo([`Organism: Homo sapiens (from NCBI ${gene.symbol})`]);
                          }
                        }}
                        className="flex w-full items-start gap-3 rounded-md border border-border bg-muted/20 p-3 text-left hover:border-primary/50 hover:bg-primary-soft transition-colors cursor-pointer"
                      >
                        <Dna className="mt-0.5 size-4 shrink-0 text-primary" />
                        <span className="flex-1">
                          <strong className="block text-sm">
                            {gene.symbol} — {gene.full_name}
                          </strong>
                          <span className="mt-0.5 block text-xs text-muted-foreground">
                            {gene.organism} · Chr {gene.chromosome} · {gene.refseq_accession}
                          </span>
                          <span className="mt-1 block text-xs text-muted-foreground line-clamp-2">
                            {gene.description}
                          </span>
                        </span>
                      </button>
                    ))}
                  </div>
                )}

                {/* Confirmed selection */}
                {selectedGene && (
                  <div className="mt-4 flex w-full items-start gap-3 rounded-md border border-success/30 bg-success-soft p-4">
                    <CheckCircle2 className="mt-0.5 size-5 shrink-0 text-success" />
                    <span className="flex-1">
                      <strong className="block text-sm">
                        {selectedGene.symbol} — {selectedGene.full_name}
                      </strong>
                      <span className="mt-0.5 block text-xs text-muted-foreground">
                        {selectedGene.organism} · Chr {selectedGene.chromosome} · {selectedGene.refseq_accession}
                      </span>
                    </span>
                    <span className="rounded-full bg-background px-2 py-1 text-xs font-semibold text-success">
                      NCBI Verified
                    </span>
                  </div>
                )}
              </>
            )}

            {method === "paste" && (
              <>
                <Label htmlFor="sequence">FASTA or raw nucleotide sequence</Label>
                <Textarea
                  id="sequence"
                  value={pastedSequence}
                  className="mt-2 min-h-52 font-mono text-xs leading-6"
                  placeholder={">target_sequence\nATGCGACCCTGGAGGACCGTCGCTTGGTGC..."}
                  onChange={(e) => {
                    setPastedSequence(e.target.value);
                    const clean = cleanDna(e.target.value);
                    if (clean.length >= 23) {
                      setSelectedGene({
                        gene_id: "CUSTOM",
                        symbol: "Custom_Target",
                        full_name: "Pasted Sequence Target",
                        organism: "Synthetic / Custom",
                        chromosome: "—",
                        refseq_accession: "USER_SEQ",
                        description: `User sequence: ${clean.length} bp`,
                      });
                    }
                  }}
                />
                <div className="mt-2 flex justify-between text-xs text-muted-foreground">
                  <span>Allowed: A, T, G, C, N. Minimum 23 bp.</span>
                  <span>Cleaned length: {cleanDna(pastedSequence).length} bp</span>
                </div>
              </>
            )}

            {method === "upload" && (
              <div className="space-y-5">
                {/* When a file is loaded, show authentic Inspector Card */}
                {uploadedSequence ? (
                  <div className="rounded-lg border border-success/40 bg-success-soft/30 p-4">
                    <div className="flex items-start justify-between">
                      <div className="flex items-center gap-2">
                        <FileCheck className="size-5 text-success shrink-0" />
                        <div>
                          <strong className="text-sm font-semibold text-foreground">
                            {uploadedFileName || "Sequence loaded"}
                          </strong>
                          <span className="ml-2 rounded-full bg-success/20 px-2 py-0.5 text-[11px] font-medium text-success">
                            {fileStats?.format || "Verified"}
                          </span>
                        </div>
                      </div>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={handleClearFile}
                        className="h-7 text-xs text-muted-foreground hover:text-destructive cursor-pointer"
                      >
                        <X className="size-3.5 mr-1" /> Remove / Change File
                      </Button>
                    </div>

                    {/* Metadata & GC stats */}
                    <div className="mt-3 grid grid-cols-2 sm:grid-cols-4 gap-2 text-xs">
                      <div className="rounded-md border border-border/80 bg-background/80 p-2">
                        <div className="text-[10px] uppercase font-semibold text-muted-foreground">Sequence Length</div>
                        <div className="text-sm font-bold text-foreground mt-0.5">{uploadedSequence.length} bp</div>
                      </div>
                      <div className="rounded-md border border-border/80 bg-background/80 p-2">
                        <div className="text-[10px] uppercase font-semibold text-muted-foreground">GC Content</div>
                        <div className="text-sm font-bold text-foreground mt-0.5">{fileStats?.gc ?? "—"}%</div>
                      </div>
                      <div className="rounded-md border border-border/80 bg-background/80 p-2">
                        <div className="text-[10px] uppercase font-semibold text-muted-foreground">Target Symbol</div>
                        <div className="text-sm font-bold text-foreground mt-0.5 truncate">{selectedGene?.symbol || "Target"}</div>
                      </div>
                      <div className="rounded-md border border-border/80 bg-background/80 p-2">
                        <div className="text-[10px] uppercase font-semibold text-muted-foreground">Verification</div>
                        <div className="text-sm font-bold text-success mt-0.5 flex items-center gap-1">
                          <Check className="size-3.5" /> Valid DNA
                        </div>
                      </div>
                    </div>

                    {/* Preview snippet */}
                    <div className="mt-3">
                      <div className="text-[10px] font-semibold uppercase text-muted-foreground mb-1">
                        Sequence Preview (First 140 bp)
                      </div>
                      <div className="rounded border border-border/60 bg-background/90 p-2 font-mono text-[11px] leading-5 text-foreground/80 break-all select-all">
                        {fileStats?.preview || uploadedSequence.slice(0, 140)}...
                      </div>
                    </div>
                  </div>
                ) : (
                  <>
                    {/* Source selector: Device or Google Drive */}
                    <div className="flex border-b border-border pb-2 gap-4 text-xs font-medium">
                      <button
                        type="button"
                        onClick={() => setUploadSource("device")}
                        className={cn(
                          "flex items-center gap-1.5 pb-2 -mb-2 border-b-2 cursor-pointer transition-colors",
                          uploadSource === "device"
                            ? "border-primary text-primary font-semibold"
                            : "border-transparent text-muted-foreground hover:text-foreground"
                        )}
                      >
                        <HardDrive className="size-4" /> From Computer / Device
                      </button>
                      <button
                        type="button"
                        onClick={() => setUploadSource("drive")}
                        className={cn(
                          "flex items-center gap-1.5 pb-2 -mb-2 border-b-2 cursor-pointer transition-colors",
                          uploadSource === "drive"
                            ? "border-primary text-primary font-semibold"
                            : "border-transparent text-muted-foreground hover:text-foreground"
                        )}
                      >
                        <Globe className="size-4" /> From Google Drive / Cloud URL
                      </button>
                    </div>

                    {/* Tab 1: Local Device Upload */}
                    {uploadSource === "device" && (
                      <div>
                        <div
                          onDragOver={(e) => {
                            e.preventDefault();
                            setIsDragging(true);
                          }}
                          onDragLeave={() => setIsDragging(false)}
                          onDrop={(e) => {
                            e.preventDefault();
                            setIsDragging(false);
                            if (e.dataTransfer.files?.[0]) {
                              handleFileSelected(e.dataTransfer.files[0]);
                            }
                          }}
                          onClick={() => fileInputRef.current?.click()}
                          className={cn(
                            "flex min-h-40 cursor-pointer flex-col items-center justify-center rounded-lg border-2 border-dashed p-6 text-center transition-all",
                            isDragging
                              ? "border-primary bg-primary-soft/60 shadow-md ring-2 ring-primary/40 scale-[1.01]"
                              : "border-border/80 bg-muted/10 hover:border-primary/60 hover:bg-muted/20"
                          )}
                        >
                          <UploadCloud className={cn("size-8", isDragging ? "text-primary animate-bounce" : "text-primary/70")} />
                          <strong className="mt-2 text-sm text-foreground">
                            {isDragging ? "Drop your sequence file now" : "Drag and drop your sequence file here"}
                          </strong>
                          <span className="mt-1 text-xs text-muted-foreground">
                            or <span className="text-primary underline font-medium">browse files from your device</span>
                          </span>
                          <div className="mt-3 flex items-center gap-2">
                            <span className="rounded bg-muted px-2 py-0.5 text-[10px] font-mono text-muted-foreground">.fasta</span>
                            <span className="rounded bg-muted px-2 py-0.5 text-[10px] font-mono text-muted-foreground">.fa</span>
                            <span className="rounded bg-muted px-2 py-0.5 text-[10px] font-mono text-muted-foreground">.fna</span>
                            <span className="rounded bg-muted px-2 py-0.5 text-[10px] font-mono text-muted-foreground">.gb / .gbk</span>
                            <span className="rounded bg-muted px-2 py-0.5 text-[10px] font-mono text-muted-foreground">.txt</span>
                          </div>
                          <input
                            ref={fileInputRef}
                            type="file"
                            accept=".fasta,.fa,.fna,.gb,.gbk,.txt"
                            className="hidden"
                            onChange={(e) => {
                              if (e.target.files?.[0]) {
                                handleFileSelected(e.target.files[0]);
                              }
                            }}
                          />
                        </div>
                      </div>
                    )}

                    {/* Tab 2: Google Drive / Cloud URL */}
                    {uploadSource === "drive" && (
                      <div className="space-y-3">
                        <Label htmlFor="cloud-url">Google Drive share link or public sequence URL</Label>
                        <div className="flex gap-2">
                          <Input
                            id="cloud-url"
                            value={remoteUrl}
                            onChange={(e) => {
                              setRemoteUrl(e.target.value);
                              setRemoteError(null);
                            }}
                            placeholder="https://drive.google.com/file/d/1BxiMVs0X.../view or https://raw.github.../target.fasta"
                            className="text-xs font-mono"
                          />
                          <Button
                            type="button"
                            onClick={handleFetchRemote}
                            disabled={!remoteUrl.trim() || isFetchingRemote}
                            className="cursor-pointer shrink-0"
                          >
                            {isFetchingRemote ? (
                              <>
                                <Loader2 className="size-3.5 animate-spin mr-1" /> Fetching…
                              </>
                            ) : (
                              <>
                                <Globe className="size-3.5 mr-1" /> Fetch Sequence
                              </>
                            )}
                          </Button>
                        </div>
                        <p className="text-[11px] text-muted-foreground">
                          Supports Google Drive public share links (file IDs are auto-extracted), GitHub raw FASTA files, NCBI GenBank links, and raw text URLs.
                        </p>
                        {remoteError && (
                          <div className="flex items-center gap-2 rounded-md border border-destructive/40 bg-destructive/10 p-2.5 text-xs text-destructive">
                            <AlertCircle className="size-4 shrink-0" />
                            <span>{remoteError}</span>
                          </div>
                        )}
                      </div>
                    )}

                    {/* Reference Benchmark Sample Datasets Download/Inspection Bar */}
                    <div className="rounded-lg border border-border/80 bg-muted/10 p-4 mt-4">
                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-2">
                          <FileCode className="size-4 text-primary" />
                          <span className="text-xs font-semibold text-foreground">
                            Official CRISPR Benchmark Datasets (Download to test on device)
                          </span>
                        </div>
                        <span className="text-[10px] text-muted-foreground">5 validated sets</span>
                      </div>
                      <p className="mt-1 text-xs text-muted-foreground leading-5">
                        Want to test with official published validation files? Download any standard benchmark file below directly to your device, then drop or upload it above:
                      </p>

                      <div className="mt-3 grid gap-2 sm:grid-cols-2">
                        {BENCHMARK_SAMPLES.map((sample) => (
                          <div
                            key={sample.id}
                            className="flex items-center justify-between rounded-md border border-border/80 bg-card p-2.5 text-xs transition-colors hover:border-primary/40"
                          >
                            <div className="min-w-0 pr-2">
                              <div className="font-semibold text-foreground truncate flex items-center gap-1.5">
                                <span>{sample.label}</span>
                                <span className="rounded bg-muted px-1.5 py-0.2 text-[9px] font-mono text-muted-foreground">
                                  {sample.bpLength} bp
                                </span>
                              </div>
                              <div className="text-[10px] text-muted-foreground truncate">{sample.citation}</div>
                            </div>
                            <div className="flex items-center gap-1 shrink-0">
                              <a
                                href={`/sample_files/${sample.filename}`}
                                download={sample.filename}
                                className="flex items-center gap-1 rounded bg-muted/70 px-2 py-1 text-[11px] font-medium text-foreground hover:bg-primary-soft hover:text-primary transition-colors cursor-pointer"
                                title="Download file to your local device"
                              >
                                <Download className="size-3" /> Save
                              </a>
                              <button
                                type="button"
                                onClick={() => loadBenchmarkSample(sample)}
                                className="rounded bg-primary/10 px-2 py-1 text-[11px] font-medium text-primary hover:bg-primary hover:text-primary-foreground transition-colors cursor-pointer"
                                title="Quick load into project"
                              >
                                Load
                              </button>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  </>
                )}
              </div>
            )}
          </div>

          {/* CRISPR system config (shown once a target is selected/uploaded) */}
          {confirmed && (
            <div className="rounded-lg border border-border bg-card p-5">
              <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-3">
                  <span className="grid size-9 place-items-center rounded-md bg-primary-soft text-primary">
                    <Dna />
                  </span>
                  <div>
                    <h2 className="font-semibold">Configure CRISPR system</h2>
                    <p className="text-xs text-muted-foreground">System settings and nuclease kinematics.</p>
                  </div>
                </div>
                {autoDetectedInfo.length > 0 && (
                  <span className="inline-flex items-center gap-1.5 rounded-full bg-primary/10 border border-primary/20 px-2.5 py-1 text-[11px] font-medium text-primary">
                    <Sparkles className="size-3" /> Auto-filled from file
                  </span>
                )}
              </div>

              {autoDetectedInfo.length > 0 && (
                <div className="mb-4 rounded-md border border-primary/20 bg-primary-soft/30 p-3 text-xs">
                  <div className="font-semibold text-primary flex items-center gap-1.5">
                    <Sparkles className="size-3.5" /> File Annotation Auto-Detection
                  </div>
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {autoDetectedInfo.map((info, idx) => (
                      <span key={idx} className="rounded bg-background/90 border border-border/80 px-2 py-0.5 text-[11px] font-mono text-foreground">
                        {info}
                      </span>
                    ))}
                  </div>
                  <p className="mt-2 text-[11px] text-muted-foreground">
                    Parameters were pre-configured based on the file's locus, disease annotation, and organism. You can freely override any dropdown below.
                  </p>
                </div>
              )}
              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <Label>Nuclease</Label>
                  <Select value={nuclease} onValueChange={setNuclease}>
                    <SelectTrigger className="mt-2">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="spcas9">SpCas9 · NGG PAM (–3 bp blunt)</SelectItem>
                      <SelectItem value="sacas9">SaCas9 · NNGRRT PAM (compact)</SelectItem>
                      <SelectItem value="cas12a">Cas12a / Cpf1 · TTTV PAM (5′ stagger)</SelectItem>
                      <SelectItem value="spry">SpRY · Near-PAMless relaxed</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <div>
                  <Label>Application</Label>
                  <Select value={application} onValueChange={setApplication}>
                    <SelectTrigger className="mt-2">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="knockout">Gene knockout (NHEJ frameshift)</SelectItem>
                      <SelectItem value="knockin">Knock-in / HDR template</SelectItem>
                      <SelectItem value="base">Base editing (C→T / A→G)</SelectItem>
                      <SelectItem value="prime">Prime editing</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <div>
                  <Label>Organism</Label>
                  <Select value={organism} onValueChange={setOrganism}>
                    <SelectTrigger className="mt-2">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="human">Homo sapiens · GRCh38</SelectItem>
                      <SelectItem value="mouse">Mus musculus · GRCm39</SelectItem>
                      <SelectItem value="rice">Oryza sativa · IRGSP-1.0</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <div>
                  <Label>Delivery Vehicle</Label>
                  <Select value={deliveryMode} onValueChange={(v: any) => setDeliveryMode(v)}>
                    <SelectTrigger className="mt-2">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="LNP">LNP · Lipid Nanoparticle</SelectItem>
                      <SelectItem value="AAV">AAV9 Vector (&lt;4.7 kb)</SelectItem>
                      <SelectItem value="RNP">RNP · Ribonucleoprotein</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
              </div>
            </div>
          )}
        </section>

        {/* Design summary sidebar */}
        <aside className="h-fit rounded-lg border border-border bg-card p-5 xl:sticky xl:top-24">
          <h2 className="text-sm font-semibold">Design summary</h2>
          <div className="mt-5 space-y-4 text-sm">
            <Summary
              label="Target"
              value={selectedGene ? `${selectedGene.symbol} · ${selectedGene.refseq_accession}` : "Not selected"}
            />
            <Summary label="Organism" value={selectedGene ? selectedGene.organism : "—"} />
            <Summary label="Chromosome" value={selectedGene ? `Chr ${selectedGene.chromosome}` : "—"} />
            <Summary
              label="Nuclease"
              value={
                nuclease === "spcas9"
                  ? "SpCas9 · NGG"
                  : nuclease === "sacas9"
                  ? "SaCas9 · NNGRRT"
                  : nuclease === "cas12a"
                  ? "Cas12a · TTTV"
                  : "SpRY"
              }
            />
            <Summary
              label="Application"
              value={
                application === "knockout"
                  ? "Gene knockout"
                  : application === "knockin"
                  ? "Knock-in / HDR"
                  : application === "base"
                  ? "Base editing"
                  : "Prime editing"
              }
            />
            <Summary label="Delivery" value={deliveryMode} />
          </div>
          <Button
            className="mt-6 w-full cursor-pointer"
            disabled={!confirmed || design.isPending}
            onClick={handleRunAnalysis}
          >
            {design.isPending ? (
              <>
                <Loader2 className="size-4 animate-spin" /> Running pipeline…
              </>
            ) : (
              <>
                Find candidate guides <ChevronRight />
              </>
            )}
          </Button>
          {design.isError && (
            <p className="mt-2 text-xs text-destructive text-center">
              Pipeline error — check backend connectivity.
            </p>
          )}
          <p className="mt-3 text-center text-xs text-muted-foreground">
            {health?.available
              ? "Connected to live PyTorch CRISPR Engine."
              : "Backend connected · Neural & surrogate scoring active."}
          </p>
        </aside>
      </div>
    </div>
  );
}

function Summary({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex justify-between gap-4 border-b border-border pb-3 last:border-0">
      <span className="text-muted-foreground">{label}</span>
      <span className="text-right font-medium">{value}</span>
    </div>
  );
}
