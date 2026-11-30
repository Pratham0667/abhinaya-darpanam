import { BrowserRouter, Routes, Route } from 'react-router-dom';
import Home      from '../pages/Home';
import Login     from '../pages/Login/Login';
import Register  from '../pages/Register/Register';
import Dashboard from '../pages/Dashboard/Dashboard';
import Practice  from '../pages/Practice';
import Feedback  from '../pages/Feedback';
import Progress  from '../pages/Progress';
import Profile   from '../pages/Profile';

export function AppRoutes() {
  return (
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
