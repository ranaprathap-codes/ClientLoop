import { createRoot } from "react-dom/client";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import "@fontsource-variable/inter/index.css";
import "../styles/app.css";
import App from "./App";
import Demo from "../features/demo/Demo";
createRoot(document.getElementById("root")).render(
  <BrowserRouter>
    <Routes>
      <Route path="/demo/*" element={<Demo />} />
      <Route path="/*" element={<App />} />
    </Routes>
  </BrowserRouter>,
);
