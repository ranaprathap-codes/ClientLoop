import {
  Link,
  Navigate,
  Route,
  Routes,
  useSearchParams,
} from "react-router-dom";
import {
  ArrowRight,
  CircleCheck,
  Database,
  Layers,
  MessageSquare,
  Sparkles,
} from "lucide-react";
import Shell from "../../layouts/Shell";
import { Header, List, Section } from "../../components/common";
import { Decision } from "../memory/Comparison";
import { report, sources, withMemory, withoutMemory } from "./snapshot";

const history = sources.filter((row) => row.category === "Reports");
const reports = [{ id: "current", date: "17 Dec", text: report }, ...history];
const metrics = [
  [MessageSquare, "Reports", reports.length, "/demo/feedback"],
  [CircleCheck, "Verified fixes", 2, "/demo/memory?show=Verified+fixes"],
  [Database, "Sources", sources.length, "/demo/memory"],
  [Layers, "Comparisons", 1, "/demo/compare"],
];

function Records({ rows }) {
  return (
    <List
      items={rows}
      render={(row) => (
        <div>
          <small>
            {row.date} 2026 · {row.category || "Latest report"}
          </small>
          <p>{row.text}</p>
        </div>
      )}
    />
  );
}

function Overview() {
  return (
    <>
      <div className="metrics">
        {metrics.map(([Icon, label, count, path]) => (
          <Link key={label} to={path}>
            <Icon />
            <div>
              {label}
              <strong>{count}</strong>
            </div>
          </Link>
        ))}
      </div>
      <div className="wave">
        <h2>
          <Sparkles /> A slow dashboard, again
        </h2>
        <p>See how the history retrieved by Hindsight changed the priority.</p>
        <Link className="btn" to="/demo/compare">
          View saved comparison <ArrowRight />
        </Link>
      </div>
      <Section title="Recent feedback" to="/demo/feedback" link="View inbox">
        <Records rows={reports.slice(0, 3)} />
      </Section>
    </>
  );
}

function Comparison() {
  return (
    <>
      <p className="run-source">{report}</p>
      <section className="run-decisions">
        <div className="pair results">
          <Decision heading="Memory off" d={withoutMemory} docs={[]} ms={944} />
          <Decision
            heading="Memory on"
            d={withMemory}
            docs={sources}
            ms={2526}
          />
        </div>
        <p className="run-meta">
          Saved Hindsight comparison · 17 Dec 2026 · Draft excerpts
        </p>
      </section>
      <Link className="btn primary" to="/demo/memory">
        View {sources.length} sources <ArrowRight />
      </Link>
    </>
  );
}

function Evidence() {
  const [params, setParams] = useSearchParams();
  const options = ["All", ...new Set(sources.map((source) => source.category))];
  const selected = options.includes(params.get("show"))
    ? params.get("show")
    : "All";
  const rows = sources.filter(
    (row) => selected === "All" || row.category === selected,
  );
  return (
    <>
      <div
        className="filters demo-filter"
        role="group"
        aria-label="Filter sources"
      >
        {options.map((label) => (
          <button
            key={label}
            aria-pressed={label === selected}
            onClick={() => setParams(label === "All" ? {} : { show: label })}
          >
            {label}
          </button>
        ))}
      </div>
      <Section
        title="Retrieved evidence"
        to="/demo/compare"
        link="Compare memory"
      >
        <Records rows={rows} />
      </Section>
    </>
  );
}

function Page({ title, children }) {
  return (
    <>
      <Header
        title={title}
        sub="Cedar & Co · Merchant dashboard · Synthetic data"
      />
      {children}
    </>
  );
}

export default function Demo() {
  return (
    <Shell demo>
      <div className="demo-status">
        <span>Read-only demo</span>
        <Link to="/">
          Exit demo <ArrowRight size={17} />
        </Link>
      </div>
      <Routes>
        <Route
          index
          element={
            <Page title="Demo workspace">
              <Overview />
            </Page>
          }
        />
        <Route
          path="feedback"
          element={
            <Page title="Feedback inbox">
              <Records rows={reports} />
              <Link className="btn" to="/demo/compare">
                View saved comparison <ArrowRight />
              </Link>
            </Page>
          }
        />
        <Route
          path="compare"
          element={
            <Page title="Compare memory">
              <Comparison />
            </Page>
          }
        />
        <Route
          path="memory"
          element={
            <Page title="Memory explorer">
              <Evidence />
            </Page>
          }
        />
        <Route path="*" element={<Navigate to="/demo" replace />} />
      </Routes>
    </Shell>
  );
}
