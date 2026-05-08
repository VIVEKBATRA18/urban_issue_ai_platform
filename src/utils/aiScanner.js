const CATEGORY_RULES = [
  { keywords: ["pothole", "road", "crack"], category: "Road Issue" },
  { keywords: ["garbage", "waste", "trash"], category: "Garbage Issue" },
  { keywords: ["water", "flood", "leak"], category: "Water Issue" },
  { keywords: ["light", "electric", "streetlight"], category: "Electricity Issue" },
];

const PRIORITY_RULES = {
  high: ["urgent", "danger", "accident"],
  low: ["minor", "small", "low"],
};

const getCategory = (normalizedText) => {
  for (const rule of CATEGORY_RULES) {
    if (rule.keywords.some((word) => normalizedText.includes(word))) {
      return rule.category;
    }
  }
  return "General Civic Issue";
};

const getPriority = (normalizedText) => {
  if (PRIORITY_RULES.high.some((word) => normalizedText.includes(word))) {
    return "High";
  }
  if (PRIORITY_RULES.low.some((word) => normalizedText.includes(word))) {
    return "Low";
  }
  return "Medium";
};

const getConfidence = () => `${Math.floor(Math.random() * 11) + 85}%`;

const getSummary = (category, priority) => {
  const categoryLabel = category.toLowerCase().replace(" issue", "-related issue");
  const urgencyText =
    priority === "High"
      ? "may require immediate attention."
      : priority === "Low"
      ? "looks minor but should still be tracked."
      : "should be addressed in the regular maintenance cycle.";

  return `This appears to be a ${categoryLabel} that ${urgencyText}`;
};

export const analyzeIssue = (description = "") => {
  const normalizedText = description.toLowerCase().trim();
  const category = getCategory(normalizedText);
  const priority = getPriority(normalizedText);
  const confidence = getConfidence();
  const summary = getSummary(category, priority);

  return {
    category,
    priority,
    confidence,
    summary,
  };
};