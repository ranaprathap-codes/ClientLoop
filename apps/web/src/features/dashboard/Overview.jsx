import { Link } from "react-router-dom";
import {
  Users,
  MessageSquare,
  Ticket,
  Clock,
  Sparkles,
  ArrowRight,
} from "lucide-react";
import { Header, NewFeedback, Section } from "../../components/common";
import { useWorkspace } from "../../hooks/workspace";
import { InboxTable } from "../feedback/Inbox";
import { Activities } from "../../components/Activities";
export default function Overview() {
  const { clients, feedback, tickets, promises, runs, settings } = useWorkspace();
  const today = new Date().toLocaleDateString("en-GB", {
    weekday: "long",
    day: "numeric",
    month: "long",
    year: "numeric",
  });
  if (!clients.length)
    return (
      <>
        <Header title="Overview" sub={settings?.name} />
        <div className="wave">
          <h2>Welcome to ClientLoop</h2>
          <p>Add a client and a project to start recording feedback.</p>
          <Link className="btn" to="/clients">
            Add your first client <ArrowRight />
          </Link>
        </div>
      </>
    );
  const latest = runs.find(
    (r) => r.experiment && r.execution_status === "complete",
  );
  const highPriority = tickets.filter(
    (t) =>
      ["high", "critical"].includes(t.priority) &&
      ["draft", "review", "open"].includes(t.status),
  ).length;
  const metrics = [
    [Users, "Clients", clients.length, "clients"],
    [MessageSquare, "Feedback", feedback.length, "feedback"],
    [
      Ticket,
      "Open tickets",
      tickets.filter((t) =>
        ["draft", "open", "review", "publishing", "uncertain"].includes(
          t.status,
        ),
      ).length,
      "tickets",
    ],
    [
      Clock,
      "Overdue promises",
      promises.filter((p) => p.progress === "overdue").length,
      "promises",
    ],
  ];
  const repeats = new Set(
    runs
      .filter((r) =>
        [
          "possible regression",
          "recurring",
          "recurring unresolved",
          "reopened",
        ].includes(r.recurrence),
      )
      .map((r) => r.feedback_id),
  );
  return (
    <>
      <Header
        title="Overview"
        sub={settings?.name ? settings.name + " · " + today : today}
      >
        <NewFeedback />
      </Header>
      <div className="metrics">
        {metrics.map(([Icon, label, n, to]) => (
          <Link key={label} to={"/" + to}>
            <Icon />
            <div>
              {label}
              <strong>{n}</strong>
            </div>
          </Link>
        ))}
      </div>
      <div className="wave">
        <h2>
          <Sparkles />
          Memory comparison
        </h2>
        <p>See how past fixes change a ticket recommendation.</p>
        <div className="actions">
          <Link className="btn" to="/compare">
            Compare runs <ArrowRight />
          </Link>
          {latest && (
            <Link to={"/activity/" + latest.id}>Latest comparison</Link>
          )}
        </div>
      </div>
      <Section title="Recent feedback" to="/feedback" link="View inbox">
        <InboxTable rows={feedback.slice(0, 3)} />
      </Section>
      <Section title="Recent agent activity" to="/activity" link="View all">
        <Activities rows={runs.slice(0, 3)} />
      </Section>
      <section className="row">
        <Link to="/tickets">
          {highPriority} high-priority{" "}
          {highPriority === 1 ? "ticket" : "tickets"}
        </Link>
        <Link to="/activity">
          {repeats.size} recurring{" "}
          {repeats.size === 1 ? "complaint" : "complaints"}
        </Link>
      </section>
    </>
  );
}
