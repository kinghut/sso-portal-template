import "./styles.css";

export const metadata = {
  title: "Cyber Lab Portal",
  description: "SSO portal with Keycloak, FastAPI and RBAC"
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="fr">
      <body>{children}</body>
    </html>
  );
}
