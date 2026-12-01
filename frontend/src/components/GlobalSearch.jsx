import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Search } from "lucide-react";
import { Input } from "./Fields";
import Button from "./Button";

export default function GlobalSearch() {
  const [query, setQuery] = useState(""); const navigate = useNavigate();
  return <form role="search" className="flex min-w-0 flex-1 items-center gap-2" onSubmit={(event) => { event.preventDefault(); if (query.trim().length >= 2) navigate(`/search?q=${encodeURIComponent(query.trim())}`); }}><Input aria-label="Global search" placeholder="Search WorkForge…" minLength={2} maxLength={100} required value={query} onChange={(event) => setQuery(event.target.value)} /><Button variant="secondary" aria-label="Search WorkForge" disabled={query.trim().length < 2}><Search size={17} /></Button></form>;
}
