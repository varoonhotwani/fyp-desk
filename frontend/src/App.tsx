import type { ReactNode } from "react";
import { Navigate, Route, Routes } from "react-router";
import { Layout } from "./components/Layout";
import { useAuth, useUser } from "./lib/auth";
import type { Role } from "./lib/types";
import { CoordinatorOverview, People, Projects } from "./pages/Coordinator";
import { GroupPage } from "./pages/GroupPage";
import { Milestones } from "./pages/Milestones";
import { Register, SignIn } from "./pages/SignIn";
import { StudentGroup } from "./pages/StudentGroup";
import { StudentOverview } from "./pages/StudentOverview";
import { StudentProposal } from "./pages/StudentProposal";
import { SupervisorDesk } from "./pages/SupervisorDesk";

/** Shows a page only to some roles. The API makes the same check, because this one is only for convenience. */
function Only({ roles, children }: { roles: Role[]; children: ReactNode }) {
  return roles.includes(useUser().role) ? children : <Navigate to="/" replace />;
}

function Home() {
  const { role } = useUser();
  if (role === "student") return <StudentOverview />;
  return role === "supervisor" ? <SupervisorDesk /> : <CoordinatorOverview />;
}

export function App() {
  const { user } = useAuth();
  if (!user) {
    return (
      <Routes>
        <Route path="/register" element={<Register />} />
        <Route path="*" element={<SignIn />} />
      </Routes>
    );
  }
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Home />} />
        <Route path="group" element={<Only roles={["student"]}><StudentGroup /></Only>} />
        <Route path="proposal" element={<Only roles={["student"]}><StudentProposal /></Only>} />
        <Route path="milestones" element={<Milestones />} />
        <Route path="groups/:id" element={<Only roles={["supervisor", "coordinator"]}><GroupPage /></Only>} />
        <Route path="projects" element={<Only roles={["coordinator"]}><Projects /></Only>} />
        <Route path="people" element={<Only roles={["coordinator"]}><People /></Only>} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
