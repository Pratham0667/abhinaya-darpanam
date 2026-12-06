import { BrowserRouter, Routes, Route } from 'react-router-dom';
import Home      from '../pages/Home';
import Login     from '../pages/Login';
import Register from "../pages/Register";
import Dashboard from '../pages/Dashboard';
import Practice  from '../pages/Practice';
import Feedback  from '../pages/Feedback';
import Progress  from '../pages/Progress';
import Profile   from '../pages/Profile';
import ProtectedRoute from '../components/ProtectedRoute';

// Central route table for public, practice, progress, and profile pages.
export function AppRoutes() {
  return (
    // BrowserRouter enables URL paths while Routes selects exactly one matching page.
    <BrowserRouter>
      <Routes>
        <Route path="/"          element={<Home />}      />
        <Route path="/login"     element={<Login />}     />
        <Route path="/register"  element={<Register />}  />
        <Route path="/dashboard" element={<ProtectedRoute><Dashboard /></ProtectedRoute>} />
        <Route path="/practice"  element={<ProtectedRoute><Practice /></ProtectedRoute>} />
        <Route path="/practice/learning/:mudraId" element={<ProtectedRoute><Practice /></ProtectedRoute>} />
        <Route path="/feedback"  element={<ProtectedRoute><Feedback /></ProtectedRoute>} />
        <Route path="/progress"  element={<ProtectedRoute><Progress /></ProtectedRoute>} />
        <Route path="/profile"   element={<ProtectedRoute><Profile /></ProtectedRoute>} />
      </Routes>
    </BrowserRouter>
  );
}
