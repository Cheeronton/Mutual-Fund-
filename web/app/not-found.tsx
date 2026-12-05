import Link from "next/link";
import { Container } from "@/components/layout/container";
import { PageHeader } from "@/components/layout/page-header";

export default function NotFound() {
  return (
    <Container>
      <PageHeader title="Page not found" lede="That address doesn't match a fund, stock or page here." />
      <Link href="/" className="text-link hover:underline">
        Go to the home page
      </Link>
    </Container>
  );
}
