import React, { createContext, useContext, useState, useEffect } from 'react';

// Define the User and Context shapes
export interface User {
  id: string;
  name: string;
  email: string;
  patientId: string;
  bloodType?: string;
  age?: number;
  allergies?: string[];
  role?: string;
  notifications?: {
    email_alerts: boolean;
    sms_alerts: boolean;
    app_reminders: boolean;
  };
  preferences?: {
    theme: string;
    language: string;
  };
}

interface AuthContextType {
  user: User | null;
  isAuthenticated: boolean;
  login: (userData: User, token: string) => void;
  logout: () => void;
  updateUser: (updates: Partial<User>) => void;
  isLoading: boolean;
}

// Create the context
const AuthContext = createContext<AuthContextType | undefined>(undefined);

// Context Provider component
export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  // Check for existing session on initial load
  useEffect(() => {
    try {
      const savedUser = localStorage.getItem('medbot_user');
      const token = localStorage.getItem('medbot_token');

      if (savedUser && token) {
        setUser(JSON.parse(savedUser));
      }
    } catch (e) {
      console.error('Session restore error:', e);
      localStorage.removeItem('medbot_user');
      localStorage.removeItem('medbot_token');
    }

    // Brief delay to allow session check
    setTimeout(() => setIsLoading(false), 300);
  }, []);

  const login = (userData: User, token: string) => {
    setUser(userData);
    localStorage.setItem('medbot_user', JSON.stringify(userData));
    localStorage.setItem('medbot_token', token);
  };

  const logout = () => {
    setUser(null);
    localStorage.removeItem('medbot_user');
    localStorage.removeItem('medbot_token');
  };

  const updateUser = (updates: Partial<User>) => {
    if (!user) return;
    const updatedUser = { ...user, ...updates };
    setUser(updatedUser);
    localStorage.setItem('medbot_user', JSON.stringify(updatedUser));
  };

  const value = {
    user,
    isAuthenticated: !!user,
    login,
    logout,
    updateUser,
    isLoading,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};

// Custom hook for easier consumption
export const useAuth = () => {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};
