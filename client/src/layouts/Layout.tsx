import { ReactNode } from 'react';
import Sidebar from '../components/Sidebar';

interface LayoutProps {
    children: ReactNode;
}

const Layout = ({ children }: LayoutProps) => {
    return (
        <div className="min-h-screen bg-slate-50 relative overflow-hidden">
            {/* Background Blobs for Glassmorphism Effect */}
            <div className="absolute top-0 left-0 w-full h-full overflow-hidden pointer-events-none z-0">
                <div className="absolute top-[-10%] left-[-10%] w-[40%] h-[40%] bg-blue-200/30 rounded-full blur-3xl" />
                <div className="absolute bottom-[10%] right-[-5%] w-[30%] h-[30%] bg-purple-200/30 rounded-full blur-3xl" />
            </div>

            <Sidebar />
            <main className="ml-20 md:ml-64 p-8 relative z-10 transition-all duration-300">
                {children}
            </main>
        </div>
    );
};

export default Layout;
