import { BrowserRouter, Routes, Route } from 'react-router-dom';
import Home      from '../pages/Home';
import Login     from '../pages/Login';
import Register from "../pages/Register";
import Dashboard from '../pages/Dashboard';
import Practice  from '../pages/Practice';
import Feedback  from '../pages/Feedback';
import Progress  from '../pages/Progress';
import Profile   from '../pages/Profile';

// Central route table for public, practice, progress, and profile pages.
export function AppRoutes() {
  return (
    // BrowserRouter enables URL paths while Routes selects exactly one matching page.
    <BrowserRouter>
      <Routes>
        <Route path="/"          element={<Home />}      />
        <Route path="/login"     element={<Login />}     />
        <Route path="/register"  element={<Register />}  />
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/practice"  element={<Practice />}  />
        <Route path="/feedback"  element={<Feedback />}  />
        <Route path="/progress"  element={<Progress />}  />
        <Route path="/profile"   element={<Profile />}   />
      </Routes>
    </BrowserRouter>
  );
}
