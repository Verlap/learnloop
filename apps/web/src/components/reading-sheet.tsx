const LINES = ["", "[animation-delay:.25s]", "w-4/5 [animation-delay:.5s]", "[animation-delay:.75s]", "w-3/5 [animation-delay:1s]"];

/** A page being read, line by line. Only a picture: the text beside it says what happens. */
export function ReadingSheet() {
  return (
    <div
      aria-hidden="true"
      className="flex h-29 w-23 flex-none flex-col gap-2.5 rounded-xl border border-divider bg-card px-3.5 py-4"
    >
      {LINES.map((line) => (
        <span key={line} className={`h-1.5 animate-read rounded-full bg-track ${line}`} />
      ))}
    </div>
  );
}
