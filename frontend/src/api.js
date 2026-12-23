const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";
export async function getDashboard(planId) {
  const response = await fetch(
    `${API_URL}/inspectors/dashboard?plan_id=${planId}`
  );

  if (!response.ok) {
    throw new Error("Unable to load inspector dashboard");
  }

  return await response.json();
}

export async function getInspectionPlan(planId) {
  const response = await fetch(
    `${API_URL}/inspection-plans/${planId}`
  );

  if (!response.ok) {
    throw new Error("Unable to load inspection plan");
  }

  return await response.json();
}

export async function generateInspectionPlan(planDate) {
  const response = await fetch(
    `${API_URL}/generate-inspection-plan`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        plan_date: planDate,
      }),
    }
  );

  if (!response.ok) {
    const errorData = await response.json();
    throw new Error(
      errorData.detail || "Unable to generate inspection plan"
    );
  }

  return await response.json();
}

export async function recordInspection(inspectionData) {
  const response = await fetch(
    `${API_URL}/record-inspection`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(inspectionData),
    }
  );

  const responseData = await response.json();

  if (!response.ok) {
    throw new Error(
      responseData.detail || "Unable to record inspection"
    );
  }

  return responseData;
}