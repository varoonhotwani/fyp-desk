import { useState } from "react";
import { NavLink, Outlet } from "react-router";
import { useAuth, useUser } from "../lib/auth";
import type { Role } from "../lib/types";

const LINKS: Record<Role, [string, string][]> = {
  student: [["/", "Overview"], ["/group", "Group"], ["/proposal", "Proposal"], ["/milestones", "Milestones"]],
  supervisor: [["/", "My desk"], ["/milestones", "Milestones"]],
  coordinator: [["/", "Overview"], ["/projects", "Projects"], ["/milestones", "Milestones"], ["/people", "People"]],
};

export function Layout() {
  const { signOut } = useAuth();
  const user = useUser();
  const [open, setOpen] = useState(false);

  return (
    <>
      <a className="skip" href="#main">Skip to content</a>
      <header className="top">
        <div className="top-in">
          <span className="brand"><img src="/icon.svg" alt="" width="28" height="28" />FYP Desk</span>
          <button type="button" className="menu-button" aria-expanded={open} onClick={() => setOpen(!open)}>
            Menu
          </button>
          <nav className={open ? "open" : ""} aria-label="Main">
            {LINKS[user.role].map(([to, label]) => (
              <NavLink key={to} to={to} end onClick={() => setOpen(false)}>{label}</NavLink>
            ))}
            <span className="who">
              {user.full_name}
              <small>{user.role}</small>
            </span>
            <button type="button" className="sign-out" onClick={signOut}>Sign out</button>
          </nav>
        </div>
      </header>
      <main id="main"><Outlet /></main>
    </>
  );
}
