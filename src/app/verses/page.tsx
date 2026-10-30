import { VerseStudioProvider } from "@/context/VerseStudioContext";
import VerseStudio from "@/components/VerseStudio";

export default function VersesPage() {
  return (
    <VerseStudioProvider>
      <VerseStudio />
    </VerseStudioProvider>
  );
}
