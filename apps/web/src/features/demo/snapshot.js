// Curated excerpts from the synthetic Cedar comparison on 17 December 2026.
// Keep the public bundle free of account IDs, raw exports and repository details.
export const report =
  "Order totals for paid orders in the last 30 days take 12 seconds to load.";

export const sources = [
  {
    id: "paid-orders",
    category: "Verified fixes",
    date: "17 Dec",
    text: "Rahul added a partial index on merchant and day for paid orders. The query returned the same total and stopped scanning the entire table.",
  },
  {
    id: "order-totals",
    category: "Verified fixes",
    date: "17 Dec",
    text: "Rahul added a compound index for dashboard order totals. The earlier benchmark met its one-second target.",
  },
  {
    id: "repeat",
    category: "Reports",
    date: "16 Dec",
    text: "Dashboard loads slowly again. It takes 12 seconds to display order totals.",
  },
  {
    id: "sale",
    category: "Reports",
    date: "10 Dec",
    text: "The dashboard loads slowly during the sale. Our team waits 15 seconds for order totals.",
  },
  {
    id: "promise",
    category: "Promise",
    date: "4 Dec",
    text: "For our dashboard we will send a performance report by 2026-12-12.",
  },
  {
    id: "updates",
    category: "Preference",
    date: "3 Dec",
    text: "Please send written incident updates for our merchant dashboard.",
  },
  {
    id: "first",
    category: "Reports",
    date: "2 Dec",
    text: "The merchant dashboard loads slowly. Order totals take 12 seconds to appear.",
  },
];

const problem =
  "## Slow loading of order totals for paid orders\n\nDisplaying order totals for paid orders for the last 30 days takes 12 seconds before loading correctly.";
const owner = "Project owner with dashboard experience.";
export const withoutMemory = {
  issue: { review: false },
  priority: { level: "medium", reason: "Based on reported impact." },
  recurrence: {
    kind: "new",
    score: 0,
    reason: "No past reports or fixes supplied.",
  },
  developers: [
    { name: "Rahul", confidence: 0.51, reason: owner },
    { name: "Kabir" },
  ],
  ticket: {
    body:
      problem +
      "\n\nSeverity medium · Urgency low · Priority medium\n\nBased on reported impact.",
  },
};
export const withMemory = {
  issue: { review: false },
  priority: {
    level: "high",
    reason: "Three reports match two verified fixes.",
  },
  recurrence: {
    kind: "possible regression",
    score: 0.85,
    reason: "Check the cause before reusing the previous fix.",
  },
  developers: [
    {
      name: "Rahul",
      confidence: 0.92,
      reason: owner + " Verified two related fixes.",
    },
    { name: "Kabir" },
  ],
  ticket: {
    body:
      problem +
      "\n\nSeverity medium · Urgency low · Priority high\n\nPossible regression. The report followed a verified fix. Check the cause before reusing it.",
  },
};
