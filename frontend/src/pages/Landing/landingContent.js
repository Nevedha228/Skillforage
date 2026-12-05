// Static marketing copy for the landing page. No statistics, testimonials or user counts live here.

export const NAV_LINKS = [
  { label: "Home", href: "#top" },
  { label: "Features", href: "#features" },
  { label: "How It Works", href: "#how" },
  { label: "Modules", href: "#modules" },
];

// Facts about the product itself (not user counts). Update these if the catalogue changes.
export const STATS = [
  { icon: "compass", value: "13", label: "Career Roles Matched" },
  { icon: "book", value: "8", label: "Skill Categories" },
  { icon: "folder", value: "10", label: "Connected Modules" },
  { icon: "target", value: "4", label: "Year-wise Plans" },
];

export const PILLARS = [
  { icon: "compass", label: "Career Guidance" },
  { icon: "code", label: "Skill Development" },
  { icon: "market", label: "Market Insights" },
  { icon: "bot", label: "AI Assistant" },
];

export const MORE_LINKS = [
  { label: "Career Discovery", to: "/careers" },
  { label: "Skill Assessment", to: "/assessments" },
  { label: "Market Intelligence", to: "/market" },
  { label: "AI Recruiter", to: "/interviews" },
  { label: "Resume Analyzer", to: "/resume" },
  { label: "Hackathons", to: "/hackathons" },
];

export const FEATURES = [
  { icon: "compass", tone: "violet", title: "Personalized Career Guidance", text: "Find the right path for your interests and skills." },
  { icon: "brain", tone: "blue", title: "AI-Powered Skill Gap Analysis", text: "Know what to learn next, based on the role you choose." },
  { icon: "trend", tone: "teal", title: "Real-World Projects", text: "Build, learn and showcase your work." },
  { icon: "code", tone: "cyan", title: "Practice & Interview Ready", text: "Sharpen your skills with focused practice." },
  { icon: "star", tone: "amber", title: "Gamified Learning", text: "Stay consistent, earn rewards for real progress." },
];

// `note` flags modules whose full functionality depends on setup, so the page never oversells them.
export const MODULES = [
  { icon: "file", tone: "orange", title: "Resume Parser", text: "Upload a PDF or DOCX resume and extract its content.", to: "/resume" },
  { icon: "shield", tone: "blue", title: "ATS Analyzer", text: "See an estimated ATS-style score with a clear breakdown.", to: "/resume" },
  { icon: "puzzle", tone: "violet", title: "Skill Gap Analyzer", text: "Find missing skills for your target career.", to: "/market" },
  { icon: "route", tone: "indigo", title: "Roadmap", text: "Follow a learning roadmap built around your goal.", to: "/roadmap" },
  { icon: "chart", tone: "teal", title: "Market Intelligence", text: "Explore skills that appear in collected job postings.", to: "/market" },
  { icon: "book", tone: "indigo", title: "Learning Hub", text: "Learn from lessons and resources linked to your path.", to: "/learning" },
  { icon: "folder", tone: "mint", title: "Project Hub", text: "Plan real projects with a stack and architecture.", to: "/projects" },
  { icon: "terminal", tone: "violet", title: "Coding Challenges", text: "Practice problems by topic and difficulty.", to: "/challenges", note: "Code runner in development" },
  { icon: "user", tone: "violet", title: "AI Recruiter & Interview", text: "Rehearse interviews and get rubric-based feedback.", to: "/interviews" },
  { icon: "trophy", tone: "amber", title: "Gamification", text: "Earn XP, badges and streaks for verified progress.", to: "/rewards" },
];

export const JOURNEY = [
  { icon: "compass", label: "Discover Your Fit", tone: "violet" },
  { icon: "puzzle", label: "Skill Gap", tone: "cyan" },
  { icon: "route", label: "Roadmap", tone: "mint" },
  { icon: "book", label: "Learning", tone: "blue" },
  { icon: "folder", label: "Projects", tone: "teal" },
  { icon: "terminal", label: "Practice", tone: "lavender" },
  { icon: "flag", label: "Interview Ready", tone: "amber" },
];

export const YEARS = [
  { year: "Year 1", tone: "blue", icon: "layers", title: "Foundations", text: "Programming fundamentals, basic problem-solving and career exploration." },
  { year: "Year 2", tone: "violet", icon: "code", title: "Core CS", text: "DSA, OOP, SQL, DBMS and Git." },
  { year: "Year 3", tone: "teal", icon: "target", title: "Specialization", text: "Advanced skills, domain focus, projects and internship preparation." },
  { year: "Year 4", tone: "orange", icon: "flag", title: "Placement Sprint", text: "Coding interviews, resume improvement, mock interviews and placement preparation." },
];

export const BENEFITS = [
  { icon: "code", title: "In-Demand Tech Skills", text: "See which skills appear in collected job postings and learn them in a sensible order." },
  { icon: "briefcase", title: "Real Project Experience", text: "Plan portfolio projects with milestones, architecture and GitHub guidance." },
  { icon: "target", title: "Industry-Aligned Learning", text: "Roadmaps follow the role you pick, not a generic syllabus." },
  { icon: "chart", title: "Career Readiness", text: "Track assessments, projects and interview practice as separate pieces of evidence." },
];

export const DEMO_STEPS = [
  "Pick a career in Career Discovery and see the skills it asks for.",
  "Take a skill assessment to find out what you can already do.",
  "Follow a roadmap built from your target role and your gaps.",
  "Learn, build projects and practise coding and interviews.",
  "Review your progress and keep improving your resume.",
];
