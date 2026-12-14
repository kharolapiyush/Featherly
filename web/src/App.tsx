import { createBrowserRouter, RouterProvider } from "react-router-dom";
import { Layout } from "./components/layout/Layout";
import { ErrorState } from "./components/States";
import { AboutPage } from "./pages/AboutPage";
import { BirdPage } from "./pages/BirdPage";
import { ExplorePage } from "./pages/ExplorePage";
import { FavouritesPage } from "./pages/FavouritesPage";
import { HistoryPage } from "./pages/HistoryPage";
import { HomePage } from "./pages/HomePage";

const router = createBrowserRouter([
  {
    element: <Layout />,
    children: [
      { path: "/", element: <HomePage /> },
      { path: "/explore", element: <ExplorePage /> },
      { path: "/birds/:id", element: <BirdPage /> },
      { path: "/history", element: <HistoryPage /> },
      { path: "/favourites", element: <FavouritesPage /> },
      { path: "/about", element: <AboutPage /> },
      { path: "*", element: <ErrorState title="Page not found" message="Check the address, or go back to the home page." /> },
    ],
  },
]);

export default function App() {
  return <RouterProvider router={router} />;
}
