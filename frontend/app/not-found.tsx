import Link from "next/link";

export default function NotFound() {
  return (
    <main className="dashboard">
      <h1>Page not found</h1>
      <p className="intro"><Link href="/">Return to Domain setup</Link></p>
    </main>
  );
}
