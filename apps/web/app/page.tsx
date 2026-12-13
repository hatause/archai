import { house } from "./house";
import Landing from "./landing";
import Hero from "./hero";
export default function Home() {
  return (
    <main>
      <Hero>
        <svg
          className="villa"
          aria-hidden
          viewBox="0 0 860 700"
          dangerouslySetInnerHTML={{ __html: house() }}
        />
      </Hero>
      <Landing />
    </main>
  );
}
