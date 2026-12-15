import { useState, useEffect } from "react";
import { checkHealth } from "../services/api";

function HealthBadge() {

    const [status, setStatus] = useState("checking");


  useEffect(() => {
    let cancelled = false; // avoids updating state after unmount

    checkHealth()
      .then((data) => {
        if (!cancelled) {
          setStatus(data.model_loaded ? "online" : "degraded");
        }
      })
      .catch(() => {
        if (!cancelled) setStatus("offline");
      });


      return () => {
      cancelled = true;
    };
  }, []);

  const labels = {
    checking: "Checking API…",
    online: "API online",
    degraded: "API up, model not loaded",
    offline: "API offline",
  };

  return <span className={`badge badge-${status}`}>{labels[status]}</span>;
}

export default HealthBadge;