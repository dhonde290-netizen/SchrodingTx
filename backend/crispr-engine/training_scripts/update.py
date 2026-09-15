import re

with open('d:/ASEP/SchrodingDx/SchrodingDx/backend/langgraph_qml.py', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Update QuantumDiseaseState
state_pattern = re.compile(r'    country_code:           str.*?(?=    # Node 2 routing)', re.DOTALL)
new_state = """    disease_category:       str                    # "ONCOLOGY" | "CARDIOLOGY" | "NEUROLOGY"

    # Input features (preprocessed)
    cleaned_features:       Dict[str, float]       # after KNN + Winsorization + Z-score
    angular_features:       List[float]            # scaled to [-p, p] for qubit encoding

"""
content = state_pattern.sub(new_state, content)

# 2. Update initialize_state
init_pattern = re.compile(r'    def initialize_state\((.*?)\) -> QuantumDiseaseState:(.*?)(?=    @classmethod)', re.DOTALL)
def replace_init(m):
    return """    def initialize_state(
        patient_id: str,
        angular_features: List[float],
        cleaned_features: Dict[str, float],
        task_id: Optional[str] = None,
    ) -> QuantumDiseaseState:
        import uuid, time
        tid = task_id or f"qdx-{uuid.uuid4().hex[:10]}"
        
        # Infer disease category from cleaned features
        category = "ONCOLOGY"
        if any(key.lower() in ["ecg", "troponin", "ck-mb"] for key in cleaned_features.keys()):
            category = "CARDIOLOGY"
        elif any(key.lower() in ["mri", "apoe", "eeg"] for key in cleaned_features.keys()):
            category = "NEUROLOGY"
            
        state: QuantumDiseaseState = {
            "task_id":                   tid,
            "patient_id":                patient_id,
            "created_at":                time.time(),
            "disease_category":          category,
            "cleaned_features":          cleaned_features,
            "angular_features":          angular_features,
            "case_type":                 "B_quantum",
            "n_qubits":                  QB_MIN,
            "encoding_strategy":         "angle",
            "pathway_scores":            {},
            "clinvar_bypasses":          [],
            "qasm_string":               None,
            "circuit_svg_path":          None,
            "execution_backend":         "pending",
            "pauli_z_expectations":      [],
            "state_purity":              0.0,
            "telemetry_checks":          {},
            "cq_score":                  0.0,
            "xai_gradients":             None,
            "biomarker_attribution":     None,
            "xai_report":                None,
            "qml_prediction":            None,
            "classical_prediction":      None,
            "final_disease_probability": 0.0,
            "prediction_consensus":      False,
            "benchmark_report":          {},
            "primary_oncogene":          None,
            "therapeutic_status":        "pending",
            "therapeutic_guides":        None,
            "current_status":            "initialized",
            "retry_count":               0,
            "errors":                    [],
            "total_wall_ms":             None,
        }
        STATE_CHECKPOINT_DB[tid] = state
        return state

"""
content = init_pattern.sub(replace_init, content)

# 3. Update run_full
run_pattern = re.compile(r'            state = await step_compliance_guard_agent\(state\).*?state = await step_meta_routing_brain\(state\)', re.DOTALL)
content = run_pattern.sub('            state = await step_meta_routing_brain(state)        # Node 2', content)

# 4. Remove Node 0 and Node 1
node01_pattern = re.compile(r'# -- Node 0: ComplianceGuardAgent.*?# -- Node 2: MetaRoutingBrain', re.DOTALL)
content = node01_pattern.sub('# -- Node 2: MetaRoutingBrain', content)

# 5. Update step_meta_routing_brain
brain_pattern = re.compile(r'    raw      = state\.get\("raw_features", \{\}\).*?(?=    n_qubits = _compute_effective_dimension\(features\))', re.DOTALL)
content = brain_pattern.sub('', content)

# Also fix the pathway decomp and clinvar bypass
pathway_pattern = re.compile(r'    pathway_scores = _decompose_pathways\(features, raw\)')
content = pathway_pattern.sub('    pathway_scores = _decompose_pathways(features)', content)

clinvar_pattern = re.compile(r'    for variant_id in raw\.values\(\):.*?bypasses\.append\(vid\)', re.DOTALL)
new_clinvar = """    for feat_name, val in features.items():
        if isinstance(feat_name, str) and "rs" in feat_name and feat_name in _PATHOGENIC_VARIANTS:
            if angles:
                angles[0] = min(math.pi / 2, angles[0] + math.pi / 2)
            bypasses.append(feat_name)"""
content = clinvar_pattern.sub(new_clinvar, content)

# Update _decompose_pathways def
decomp_def_pattern = re.compile(r'def _decompose_pathways\(features: Dict\[str, float\], raw: Dict\[str, Any\]\) -> Dict\[str, float\]:')
content = decomp_def_pattern.sub('def _decompose_pathways(features: Dict[str, float]) -> Dict[str, float]:', content)

with open('d:/ASEP/SchrodingDx/SchrodingDx/backend/langgraph_qml.py', 'w', encoding='utf-8') as f:
    f.write(content)
