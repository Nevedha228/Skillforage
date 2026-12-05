// Primary navigation mirrors the design mockup. "More tools" keeps every existing page reachable.
export const PRIMARY_NAV = [
  { label: "Dashboard", path: "/dashboard", icon: "dashboard" },
  { label: "Career Discovery", path: "/careers", icon: "compass" },
  { label: "Skill Assessment", path: "/assessments", icon: "assessment" },
  { label: "Market Intelligence", path: "/market", icon: "market" },
  { label: "Roadmap", path: "/roadmap", icon: "roadmap" },
  { label: "Learning Hub", path: "/learning", icon: "book" },
  { label: "Projects", path: "/projects", icon: "folder" },
  { label: "Interview Hub", path: "/interviews", icon: "interview" },
  { label: "Resume", path: "/resume", icon: "resume" },
  { label: "Hackathons", path: "/hackathons", icon: "hackathon" },
  { label: "Rewards / Streaks", path: "/rewards", icon: "rewards" },
  { label: "Emergency Mode", path: "/sprint", icon: "emergency" },
  { label: "AI Assistant", path: "/recruiter", icon: "bot" },
];

export const MORE_NAV = [
  { label: "Assessment History", path: "/assessment-history", icon: "history" },
  { label: "Skill Evidence", path: "/skills", icon: "shield" },
  { label: "Coding Practice", path: "/coding", icon: "terminal" },
];

export const ALL_NAV = [...PRIMARY_NAV, ...MORE_NAV];

export const BOTTOM_NAV = [
  { label: "Home", path: "/dashboard", icon: "home" },
  { label: "Learn", path: "/learning", icon: "book" },
  { label: "Resume", path: "/resume", icon: "resume" },
];
