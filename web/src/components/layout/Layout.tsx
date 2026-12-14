import { useEffect } from "react";
import { Outlet, useLocation } from "react-router-dom";
import { config } from "../../config";
import { Footer } from "./Footer";
import { Header } from "./Header";

export function Layout() {
  const { pathname } = useLocation();

  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pathname]);

  return (
    <div className="flex min-h-screen flex-col">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-50 focus:rounded-full focus:bg-forest focus:px-4 focus:py-2 focus:text-paper">
        Skip to content
      </a>
      {config.demoMode && (
        <div className="bg-sky px-4 py-1.5 text-center text-xs font-medium text-forest-deep">
          Demo mode: no backend connected. Results use clearly marked sample data.
        </div>
      )}
      <Header />
      {/* key={pathname} replays the enter animation on every page change */}
      <main id="main" key={pathname} className="page-enter flex-1">
        <Outlet />
      </main>
      <Footer />
    </div>
  );
}
