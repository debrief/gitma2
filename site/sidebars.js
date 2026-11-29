module.exports = {
  docs: [
    { type: "doc", id: "index", label: "Welcome" },
    { type: "doc", id: "glossary", label: "Glossary" },
    { type: "doc", id: "data-dictionary", label: "Data dictionary" },
    { type: "category", label: "Process", items: ["process/reporting", "process/registration"] },
    {
      type: "category",
      label: "Algorithms",
      items: ["algorithms/physics-layer", "algorithms/gate1-model", "algorithms/least-squares", "algorithms/ekf-imm", "algorithms/crb", "algorithms/detector", "algorithms/segmentation", "algorithms/gate2-model", "algorithms/calibration"],
    },
  ],
};
