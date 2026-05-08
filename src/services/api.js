const API_BASE_URL = "http://localhost:8000";

export async function uploadImage(imageFile) {
  try {
    const formData = new FormData();
    formData.append("image", imageFile);

    const response = await fetch(`${API_BASE_URL}/predict`, {
      method: "POST",
      body: formData,
    });

    let payload = null;
    try {
      payload = await response.json();
    } catch (parseError) {
      throw new Error("Invalid server response.");
    }

    if (!response.ok) {
      const message = payload?.detail || "Failed to analyze image. Please try again.";
      throw new Error(message);
    }

    if (
      !payload ||
      typeof payload !== "object" ||
      !payload.predictions ||
      !payload.confidence ||
      !payload.final_prediction
    ) {
      throw new Error("Incomplete prediction response.");
    }

    return payload;
  } catch (error) {
    if (error instanceof TypeError) {
      throw new Error("Network error. Please check backend connection.");
    }
    throw error;
  }
}

export async function adminLogin(email, password) {
  const response = await fetch(`${API_BASE_URL}/admin/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });

  const payload = await response.json();
  if (!response.ok) {
    throw new Error(payload?.detail || "Admin login failed.");
  }
  return payload;
}

export async function verifyAdminToken(token) {
  const response = await fetch(`${API_BASE_URL}/admin/verify`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ token }),
  });
  if (!response.ok) {
    return { valid: false };
  }
  return response.json();
}
