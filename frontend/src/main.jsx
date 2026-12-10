import { createRoot } from 'react-dom/client';
import 'bootstrap/dist/css/bootstrap.min.css';
import './theme/tokens.css';
import './theme/components.css';
import { ThemeProvider } from './theme/ThemeContext.jsx';
import { AuthProvider } from './auth.jsx';
import { Router } from './router.jsx';
import App from './App.jsx';

createRoot(document.getElementById('root')).render(
  <ThemeProvider><AuthProvider><Router><App /></Router></AuthProvider></ThemeProvider>,
);
