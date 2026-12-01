
console.log("LocalStay Admin Dashboard loaded.");


// ==================================================
// 1. API CONFIGURATION AND STATE
// ==================================================

const API_BASE = "http://127.0.0.1:8000/api";

let adminToken = sessionStorage.getItem("localstay_admin_token");

let currentAdmin = null;

let allProperties = [];

let allAdminUsers = [];

let allAdminEvidence = [];

let evidencePreviewUrl = null;


// ==================================================
// 2. HTML ELEMENTS
// ==================================================

// Admin login
const loginPanel = document.querySelector("#admin-login-panel");
const dashboardPanel = document.querySelector("#admin-dashboard");

const loginForm = document.querySelector("#admin-login-form");
const loginButton = document.querySelector("#admin-login-button");
const loginMessage = document.querySelector("#admin-login-message");

const logoutButton = document.querySelector("#admin-logout");

const welcomeName = document.querySelector("#admin-welcome-name");
const accountEmail = document.querySelector("#admin-account-email");


// Property management
const propertiesList = document.querySelector("#admin-properties-list");
const propertiesMessage = document.querySelector("#admin-properties-message");

const listingFilter = document.querySelector("#listing-filter");
const refreshButton = document.querySelector("#refresh-properties");


// User management
const usersList = document.querySelector("#admin-users-list");
const usersMessage = document.querySelector("#admin-users-message");

const userRoleFilter = document.querySelector("#user-role-filter");
const userStatusFilter = document.querySelector("#user-status-filter");

const refreshUsersButton = document.querySelector("#refresh-users");


// Evidence management
const evidenceList = document.querySelector("#admin-evidence-list");
const evidenceMessage = document.querySelector("#admin-evidence-message");

const evidenceStatusFilter = document.querySelector("#evidence-status-filter");
const evidenceTypeFilter = document.querySelector("#evidence-type-filter");

const refreshEvidenceButton = document.querySelector("#refresh-evidence");


// Evidence preview modal
const evidenceModal = document.querySelector("#admin-evidence-modal");
const evidencePreview = document.querySelector("#admin-evidence-preview");

const evidenceDownload = document.querySelector("#admin-evidence-download");

const evidenceModalTitle = document.querySelector(
    "#admin-evidence-modal-title"
);

const evidenceModalInfo = document.querySelector(
    "#admin-evidence-modal-info"
);
// ========================================
// BUSINESS INTELLIGENCE
// ========================================

const biQuestionForm = document.querySelector("#bi-question-form");

const biQuestionInput = document.querySelector("#bi-question");

const biAskButton = document.querySelector("#bi-ask-button");

const biMessage = document.querySelector("#bi-message");

const biResultPanel = document.querySelector("#bi-result-panel");

const biResultTitle = document.querySelector("#bi-result-title");

const biResultAnswer = document.querySelector("#bi-result-answer");

const biResultData = document.querySelector("#bi-result-data");

const biResultSources = document.querySelector("#bi-result-sources");

const biResultLimitations = document.querySelector("#bi-result-limitations");

const biExampleButtons = document.querySelectorAll(".admin-bi-example");

// ==================================================
// 3. API REQUEST HELPER
// ==================================================

async function apiRequest(endpoint, options = {}) {

    const headers = {
        ...options.headers
    };

    if (adminToken) {

        headers.Authorization = `Bearer ${adminToken}`;

    }

    // JSON content type for JSON requests.
    if (
        options.body &&
        !(options.body instanceof FormData)
    ) {

        headers["Content-Type"] = "application/json";

    }

    const response = await fetch(
        `${API_BASE}${endpoint}`,
        {
            ...options,
            headers
        }
    );

    const data = await response.json().catch(() => null);

    if (!response.ok) {

        let message = `Request failed: ${response.status}`;

        if (Array.isArray(data?.detail)) {

            message = data.detail
                .map(error => error.msg)
                .join(", ");

        } else if (data?.detail) {

            message = data.detail;

        }

        throw new Error(message);

    }

    return data;

}


// ==================================================
// 4. DISPLAY LOGIN AND DASHBOARD
// ==================================================

function showAdminLogin() {

    loginPanel.hidden = false;

    dashboardPanel.hidden = true;

    logoutButton.hidden = true;

}


function showAdminDashboard() {

    loginPanel.hidden = true;

    dashboardPanel.hidden = false;

    logoutButton.hidden = false;

}


// ==================================================
// 5. ADMIN LOGIN
// ==================================================

loginForm.addEventListener("submit", async function(event) {

    event.preventDefault();

    loginButton.disabled = true;

    loginButton.textContent = "Logging in...";

    loginMessage.textContent = "";

    const email = document.querySelector(
        "#admin-email"
    ).value.trim();

    const password = document.querySelector(
        "#admin-password"
    ).value;

    try {

        const result = await apiRequest(
            "/auth/login",
            {
                method: "POST",

                body: JSON.stringify({
                    email: email,
                    password: password
                })
            }
        );

        if (result.user.role !== "admin") {

            throw new Error(
                "This dashboard is only available to administrators."
            );

        }

        adminToken = result.access_token;

        sessionStorage.setItem(
            "localstay_admin_token",
            adminToken
        );

        await initializeAdminDashboard();

        loginForm.reset();

    } catch(error) {

        adminToken = null;

        sessionStorage.removeItem("localstay_admin_token");

        showAdminLogin();

        loginMessage.textContent = error.message;

    } finally {

        loginButton.disabled = false;

        loginButton.textContent = "Log in as Admin";

    }

});


// ==================================================
// 6. VERIFY ADMIN ACCOUNT AND INITIALIZE DASHBOARD
// ==================================================

async function initializeAdminDashboard() {

    currentAdmin = await apiRequest("/auth/me");

    if (currentAdmin.role !== "admin") {

        throw new Error(
            "Administrator access required."
        );

    }

    welcomeName.textContent =
        `Welcome, ${currentAdmin.full_name}`;

    accountEmail.textContent =
        currentAdmin.email;

    showAdminDashboard();

    // Load all three dashboard modules.
    await loadAdminProperties();

    await loadAdminUsers();

    await loadAdminEvidence();

}


// ==================================================
// 7. COMMON HELPER FUNCTIONS
// ==================================================

function createAdminText(tag, text, className = "") {

    const element = document.createElement(tag);

    element.textContent = text;

    if (className) {

        element.className = className;

    }

    return element;

}


function createStatusBadge(status) {

    return createAdminText(
        "span",
        String(status)
            .replaceAll("_", " ")
            .toUpperCase(),
        `admin-status-badge ${status}`
    );

}


function formatAdminINR(amount) {

    return new Intl.NumberFormat("en-IN", {

        style: "currency",

        currency: "INR",

        maximumFractionDigits: 0

    }).format(Number(amount));

}


function formatUserDate(dateValue) {

    if (!dateValue) {

        return "Date unavailable";

    }

    const date = new Date(dateValue);

    if (Number.isNaN(date.getTime())) {

        return "Date unavailable";

    }

    return new Intl.DateTimeFormat("en-IN", {

        day: "2-digit",

        month: "short",

        year: "numeric"

    }).format(date);

}


// ==================================================
// 8. PROPERTY MANAGEMENT
// ==================================================


// LOAD ALL PROPERTIES

async function loadAdminProperties() {

    propertiesMessage.textContent = "Loading properties...";

    propertiesList.textContent = "Loading property listings...";

    refreshButton.disabled = true;

    try {

        allProperties = await apiRequest(
            "/admin/properties"
        );

        updateAdminStatistics();

        renderAdminProperties();

        propertiesMessage.textContent =
            `${allProperties.length} properties retrieved successfully.`;

    } catch(error) {

        propertiesList.textContent =
            "Unable to load property listings.";

        propertiesMessage.textContent = error.message;

        if (
            error.message.includes("401") ||
            error.message.toLowerCase().includes("invalid or expired access token")
        ) {

            handleAdminSessionExpired();

        }

    } finally {

        refreshButton.disabled = false;

    }

}


// UPDATE PROPERTY STATISTICS

function updateAdminStatistics() {

    const total = allProperties.length;

    const pending = allProperties.filter(
        p => p.listing_status === "pending"
    ).length;

    const approved = allProperties.filter(
        p => p.listing_status === "approved"
    ).length;

    const rejected = allProperties.filter(
        p => p.listing_status === "rejected"
    ).length;

    document.querySelector(
        "#total-properties"
    ).textContent = total;

    document.querySelector(
        "#pending-properties"
    ).textContent = pending;

    document.querySelector(
        "#approved-properties"
    ).textContent = approved;

    document.querySelector(
        "#rejected-properties"
    ).textContent = rejected;

}


// CREATE VERIFICATION SELECT

function createVerificationSelect(
    field,
    labelText,
    currentValue
) {

    const label = document.createElement("label");

    label.textContent = labelText;

    const select = document.createElement("select");

    select.name = field;

    const options = [
        "not_reviewed",
        "pending",
        "verified",
        "rejected"
    ];

    options.forEach(function(status) {

        const option = document.createElement("option");

        option.value = status;

        option.textContent =
            status.replaceAll("_", " ").toUpperCase();

        select.appendChild(option);

    });

    select.value = currentValue || "not_reviewed";

    label.appendChild(select);

    return label;

}


// RENDER PROPERTY CARDS

function renderAdminProperties() {

    propertiesList.replaceChildren();

    const selectedStatus = listingFilter.value;

    const filteredProperties = selectedStatus

        ? allProperties.filter(
            p => p.listing_status === selectedStatus
        )

        : allProperties;


    if (filteredProperties.length === 0) {

        propertiesList.textContent =
            "No properties found for this filter.";

        return;

    }


    filteredProperties.forEach(function(property) {

        const card = document.createElement("article");

        card.className = "admin-property-card";


        // Property name
        const heading = createAdminText(
            "h3",
            property.name
        );


        // Location
        const location = createAdminText(
            "p",
            `${property.locality}, ${property.city}, ${property.state}`
        );


        // Owner
        const owner = createAdminText(
            "p",
            `Owner: ${property.owner_name} (${property.owner_email})`
        );


        // Details
        const details = createAdminText(
            "p",
            `${property.property_type} · ${property.max_guests} guests · ${property.bedrooms} bedrooms · ${property.bathrooms} bathrooms`
        );


        // Price
        const price = createAdminText(
            "p",
            `${formatAdminINR(property.price_per_night)} per night`
        );


        // Status
        const meta = document.createElement("div");

        meta.className = "admin-property-meta";

        meta.appendChild(
            createStatusBadge(property.listing_status)
        );

        if (!property.is_active) {

            meta.appendChild(
                createStatusBadge("inactive")
            );

        }


        // Description
        const description = createAdminText(
            "p",
            property.description
        );


        // StayTrust section
        const verificationSection = document.createElement("section");

        verificationSection.className =
            "admin-verification-section";

        const verificationHeading = createAdminText(
            "h4",
            "StayTrust verification"
        );

        const reviewForm = document.createElement("form");

        reviewForm.className = "admin-review-form";


        const identitySelect = createVerificationSelect(
            "owner_identity_status",
            "Owner identity",
            property.owner_identity_status
        );

        const contactSelect = createVerificationSelect(
            "contact_status",
            "Contact verification",
            property.contact_status
        );

        const addressSelect = createVerificationSelect(
            "address_status",
            "Address verification",
            property.address_status
        );

        const photoSelect = createVerificationSelect(
            "photo_review_status",
            "Photo review",
            property.photo_review_status
        );


        const saveButton = document.createElement("button");

        saveButton.type = "submit";

        saveButton.className = "admin-primary-button";

        saveButton.textContent = "Save verification checks";


        reviewForm.append(
            identitySelect,
            contactSelect,
            addressSelect,
            photoSelect,
            saveButton
        );


        // SAVE VERIFICATION STATUSES

        reviewForm.addEventListener("submit", async function(event) {

            event.preventDefault();

            saveButton.disabled = true;

            saveButton.textContent = "Saving...";

            const reviewData = {

                owner_identity_status:
                    reviewForm.elements.owner_identity_status.value,

                contact_status:
                    reviewForm.elements.contact_status.value,

                address_status:
                    reviewForm.elements.address_status.value,

                photo_review_status:
                    reviewForm.elements.photo_review_status.value

            };

            try {

                await apiRequest(
                    `/admin/properties/${property.id}/review`,
                    {
                        method: "PATCH",

                        body: JSON.stringify(reviewData)
                    }
                );

                propertiesMessage.textContent =
                    `StayTrust checks saved for ${property.name}.`;

                await loadAdminProperties();

            } catch(error) {

                propertiesMessage.textContent = error.message;

                saveButton.disabled = false;

                saveButton.textContent =
                    "Save verification checks";

            }

        });


        // PROPERTY DECISION BUTTONS

        const decisionActions = document.createElement("div");

        decisionActions.className = "admin-decision-actions";


        const allVerified = [

            property.owner_identity_status,

            property.contact_status,

            property.address_status,

            property.photo_review_status

        ].every(status => status === "verified");


        // APPROVE BUTTON

        const approveButton = document.createElement("button");

        approveButton.type = "button";

        approveButton.className = "admin-approve-button";

        approveButton.textContent =
            property.listing_status === "approved"
                ? "Already approved"
                : "Approve listing";

        approveButton.disabled =
            !allVerified || property.listing_status === "approved";

        approveButton.title = allVerified
            ? "Approve this property"
            : "All four verification checks must be verified first.";


        approveButton.addEventListener("click", async function() {

            if (!allVerified) {

                return;

            }

            const confirmed = window.confirm(
                `Approve ${property.name} for public listing?`
            );

            if (!confirmed) {

                return;

            }

            approveButton.disabled = true;

            approveButton.textContent = "Approving...";

            try {

                await apiRequest(
                    `/admin/properties/${property.id}/review`,
                    {
                        method: "PATCH",

                        body: JSON.stringify({
                            listing_status: "approved"
                        })
                    }
                );

                propertiesMessage.textContent =
                    `${property.name} approved successfully.`;

                await loadAdminProperties();

            } catch(error) {

                propertiesMessage.textContent = error.message;

                approveButton.disabled = false;

                approveButton.textContent = "Approve listing";

            }

        });


        // REJECT BUTTON

        const rejectButton = document.createElement("button");

        rejectButton.type = "button";

        rejectButton.className = "admin-reject-button";

        rejectButton.textContent = "Reject listing";

        rejectButton.disabled =
            property.listing_status === "rejected";


        rejectButton.addEventListener("click", async function() {

            const confirmed = window.confirm(
                `Reject ${property.name}? The listing will be deactivated.`
            );

            if (!confirmed) {

                return;

            }

            rejectButton.disabled = true;

            rejectButton.textContent = "Rejecting...";

            try {

                await apiRequest(
                    `/admin/properties/${property.id}/review`,
                    {
                        method: "PATCH",

                        body: JSON.stringify({
                            listing_status: "rejected"
                        })
                    }
                );

                propertiesMessage.textContent =
                    `${property.name} rejected successfully.`;

                await loadAdminProperties();

            } catch(error) {

                propertiesMessage.textContent = error.message;

                rejectButton.disabled = false;

                rejectButton.textContent = "Reject listing";

            }

        });


        decisionActions.append(
            approveButton,
            rejectButton
        );


        const actionMessage = createAdminText(
            "p",
            allVerified
                ? "All verification checks are complete."
                : "Complete all four verification checks before approving.",
            "admin-action-message"
        );


        verificationSection.append(
            verificationHeading,
            reviewForm,
            decisionActions,
            actionMessage
        );


        card.append(
            heading,
            location,
            owner,
            details,
            price,
            meta,
            description,
            verificationSection
        );

        propertiesList.appendChild(card);

    });

}


// PROPERTY FILTER

listingFilter.addEventListener("change", function() {

    renderAdminProperties();

});


// PROPERTY REFRESH

refreshButton.addEventListener("click", function() {

    loadAdminProperties();

});


// ==================================================
// 9. USER MANAGEMENT
// ==================================================


// LOAD ALL USERS

async function loadAdminUsers() {

    usersMessage.textContent = "Loading user accounts...";

    usersList.textContent = "Loading users...";

    refreshUsersButton.disabled = true;

    try {

        allAdminUsers = await apiRequest("/admin/users");

        updateUserStatistics();

        renderAdminUsers();

        usersMessage.textContent =
            `${allAdminUsers.length} user accounts retrieved successfully.`;

    } catch(error) {

        usersList.textContent =
            "Unable to load user accounts.";

        usersMessage.textContent = error.message;

        if (error.message.includes("401")) {

            handleAdminSessionExpired();

        }

    } finally {

        refreshUsersButton.disabled = false;

    }

}


// UPDATE USER COUNTS

function updateUserStatistics() {

    const guests = allAdminUsers.filter(
        user => user.role === "guest"
    ).length;

    const owners = allAdminUsers.filter(
        user => user.role === "owner"
    ).length;

    const admins = allAdminUsers.filter(
        user => user.role === "admin"
    ).length;


    document.querySelector(
        "#user-total-count"
    ).textContent = allAdminUsers.length;

    document.querySelector(
        "#user-guest-count"
    ).textContent = guests;

    document.querySelector(
        "#user-owner-count"
    ).textContent = owners;

    document.querySelector(
        "#user-admin-count"
    ).textContent = admins;

}


// RENDER USERS

function renderAdminUsers() {

    usersList.replaceChildren();

    const selectedRole = userRoleFilter.value;

    const selectedStatus = userStatusFilter.value;


    const filteredUsers = allAdminUsers.filter(function(user) {

        const matchesRole =
            !selectedRole || user.role === selectedRole;

        const matchesStatus =
            !selectedStatus ||
            String(user.is_active) === selectedStatus;

        return matchesRole && matchesStatus;

    });


    if (filteredUsers.length === 0) {

        usersList.textContent =
            "No user accounts match the selected filters.";

        return;

    }


    filteredUsers.forEach(function(user) {

        const card = document.createElement("article");

        card.className = "admin-user-card";


        const heading = createAdminText(
            "h3",
            user.full_name
        );


        const email = createAdminText(
            "p",
            `Email: ${user.email}`
        );


        const userId = createAdminText(
            "p",
            `User ID: ${user.id}`
        );


        const createdAt = createAdminText(
            "p",
            `Registered: ${formatUserDate(user.created_at)}`
        );


        const badges = document.createElement("div");

        badges.className = "admin-user-badges";


        const roleBadge = createAdminText(
            "span",
            user.role.toUpperCase(),
            `admin-user-badge ${user.role}`
        );


        const statusBadge = createAdminText(
            "span",
            user.is_active ? "ACTIVE" : "INACTIVE",
            `admin-user-badge ${user.is_active ? "active" : "inactive"}`
        );


        badges.append(roleBadge, statusBadge);


        const actionArea = document.createElement("div");

        actionArea.className = "admin-user-action";


        const button = document.createElement("button");

        button.type = "button";

        button.className = user.is_active
            ? "admin-secondary-button deactivate-user-button"
            : "admin-primary-button";

        button.textContent = user.is_active
            ? "Deactivate account"
            : "Activate account";


        const isCurrentAdmin =
            currentAdmin && user.id === currentAdmin.id;


        if (isCurrentAdmin && user.is_active) {

            button.disabled = true;

            button.textContent = "Your admin account";

            const note = createAdminText(
                "p",
                "You cannot deactivate your own account.",
                "admin-self-note"
            );

            actionArea.appendChild(note);

        } else {

            button.addEventListener("click", function() {

                updateAdminUserStatus(user, button);

            });

        }


        actionArea.appendChild(button);

        card.append(
            heading,
            email,
            userId,
            createdAt,
            badges,
            actionArea
        );

        usersList.appendChild(card);

    });

}


// ACTIVATE OR DEACTIVATE ACCOUNT

async function updateAdminUserStatus(user, button) {

    const newStatus = !user.is_active;

    const action = newStatus
        ? "activate"
        : "deactivate";

    const confirmed = window.confirm(
        `Are you sure you want to ${action} ${user.full_name}'s account?`
    );

    if (!confirmed) {

        return;

    }

    button.disabled = true;

    button.textContent =
        newStatus ? "Activating..." : "Deactivating...";

    usersMessage.textContent =
        "Updating account status...";

    try {

        await apiRequest(
            `/admin/users/${user.id}/status`,
            {
                method: "PATCH",

                body: JSON.stringify({
                    is_active: newStatus
                })
            }
        );

        usersMessage.textContent =
            `${user.full_name}'s account has been ${newStatus ? "activated" : "deactivated"}.`;

        await loadAdminUsers();

    } catch(error) {

        usersMessage.textContent = error.message;

        button.disabled = false;

        button.textContent =
            newStatus ? "Activate account" : "Deactivate account";

    }

}


// USER FILTERS

userRoleFilter.addEventListener("change", function() {

    renderAdminUsers();

});


userStatusFilter.addEventListener("change", function() {

    renderAdminUsers();

});


// REFRESH USERS

refreshUsersButton.addEventListener("click", function() {

    loadAdminUsers();

});


// ==================================================
// 10. STAYTRUST EVIDENCE MANAGEMENT
// ==================================================


// LOAD EVIDENCE

async function loadAdminEvidence() {

    evidenceMessage.textContent = "Loading evidence...";

    evidenceList.textContent = "Loading submitted evidence...";

    refreshEvidenceButton.disabled = true;

    try {

        allAdminEvidence = await apiRequest(
            "/admin/evidence"
        );

        updateEvidenceStatistics();

        renderAdminEvidence();

        evidenceMessage.textContent =
            `${allAdminEvidence.length} evidence records retrieved successfully.`;

    } catch(error) {

        evidenceList.textContent =
            "Unable to load submitted evidence.";

        evidenceMessage.textContent = error.message;

        if (error.message.includes("401")) {

            handleAdminSessionExpired();

        }

    } finally {

        refreshEvidenceButton.disabled = false;

    }

}


// UPDATE EVIDENCE STATISTICS

function updateEvidenceStatistics() {

    const pending = allAdminEvidence.filter(
        item => item.review_status === "pending"
    ).length;

    const verified = allAdminEvidence.filter(
        item => item.review_status === "verified"
    ).length;

    const rejected = allAdminEvidence.filter(
        item => item.review_status === "rejected"
    ).length;


    document.querySelector(
        "#evidence-total-count"
    ).textContent = allAdminEvidence.length;

    document.querySelector(
        "#evidence-pending-count"
    ).textContent = pending;

    document.querySelector(
        "#evidence-verified-count"
    ).textContent = verified;

    document.querySelector(
        "#evidence-rejected-count"
    ).textContent = rejected;

}


// EVIDENCE TYPE LABEL

function getEvidenceTypeLabel(type) {

    const labels = {

        owner_identity: "Owner identity",

        contact: "Contact verification",

        address: "Property address",

        property_photo: "Property photo"

    };

    return labels[type] || type;

}


// FILE SIZE FORMATTER

function formatEvidenceSize(bytes) {

    if (bytes < 1024) {

        return `${bytes} bytes`;

    }

    if (bytes < 1024 * 1024) {

        return `${(bytes / 1024).toFixed(1)} KB`;

    }

    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;

}


// CREATE EVIDENCE REVIEW FORM

function createEvidenceReviewForm(evidence) {

    const form = document.createElement("form");

    form.className = "admin-evidence-note";


    const label = document.createElement("label");

    label.textContent = "Admin review note";


    const textarea = document.createElement("textarea");

    textarea.name = "review_note";

    textarea.maxLength = 1000;

    textarea.placeholder =
        "Enter review observations or rejection reason...";


    label.appendChild(textarea);


    const actions = document.createElement("div");

    actions.className = "admin-evidence-review-actions";


    const verifyButton = document.createElement("button");

    verifyButton.type = "button";

    verifyButton.className = "admin-evidence-verify-button";

    verifyButton.textContent = "Mark verified";


    const rejectButton = document.createElement("button");

    rejectButton.type = "button";

    rejectButton.className = "admin-evidence-reject-button";

    rejectButton.textContent = "Reject evidence";


    verifyButton.addEventListener("click", function() {

        submitEvidenceReview(
            evidence,
            "verified",
            textarea,
            verifyButton,
            rejectButton
        );

    });


    rejectButton.addEventListener("click", function() {

        submitEvidenceReview(
            evidence,
            "rejected",
            textarea,
            verifyButton,
            rejectButton
        );

    });


    actions.append(
        verifyButton,
        rejectButton
    );

    form.append(
        label,
        actions
    );

    return form;

}


// SUBMIT EVIDENCE REVIEW

async function submitEvidenceReview(
    evidence,
    newStatus,
    textarea,
    verifyButton,
    rejectButton
) {

    const reviewNote = textarea.value.trim();

    if (
        newStatus === "rejected" &&
        !reviewNote
    ) {

        evidenceMessage.textContent =
            "Please provide a reason before rejecting evidence.";

        textarea.focus();

        return;

    }


    const confirmed = window.confirm(
        `Are you sure you want to mark this evidence as ${newStatus.toUpperCase()}?`
    );

    if (!confirmed) {

        return;

    }

    verifyButton.disabled = true;

    rejectButton.disabled = true;

    evidenceMessage.textContent =
        "Submitting evidence review...";


    try {

        await apiRequest(
            `/admin/evidence/${evidence.id}/review`,
            {
                method: "PATCH",

                body: JSON.stringify({

                    review_status: newStatus,

                    review_note: reviewNote || null

                })
            }
        );

        evidenceMessage.textContent =
            `Evidence ${evidence.id} marked ${newStatus}.`;


        // Refresh evidence records and property information.
        await loadAdminEvidence();

        await loadAdminProperties();

    } catch(error) {

        evidenceMessage.textContent = error.message;

        verifyButton.disabled = false;

        rejectButton.disabled = false;

    }

}


// ==================================================
// 11. PRIVATE EVIDENCE FILE PREVIEW
// ==================================================


// OPEN PRIVATE EVIDENCE

async function openAdminEvidence(evidence) {

    evidenceMessage.textContent =
        "Retrieving private evidence...";


    const supportedTypes = [

        "application/pdf",

        "image/jpeg",

        "image/png",

        "image/webp"

    ];


    if (!supportedTypes.includes(evidence.content_type)) {

        evidenceMessage.textContent =
            "This file format cannot be previewed.";

        return;

    }


    try {

        // Close any previous preview.
        closeEvidenceModal();


        // Fetch using Admin JWT.
        const response = await fetch(
            `${API_BASE}/admin/evidence/${evidence.id}/file`,
            {
                method: "GET",

                headers: {
                    Authorization: `Bearer ${adminToken}`
                }
            }
        );


        if (!response.ok) {

            const errorData = await response.json().catch(
                () => null
            );

            throw new Error(
                errorData?.detail ||
                `File retrieval failed: ${response.status}`
            );

        }


        const blob = await response.blob();


        if (
            blob.type &&
            blob.type !== evidence.content_type
        ) {

            throw new Error(
                "The downloaded file type does not match its evidence record."
            );

        }


        evidencePreview.replaceChildren();


        // Temporary browser URL for private preview.
        evidencePreviewUrl = URL.createObjectURL(blob);


        // PDF PREVIEW

        if (evidence.content_type === "application/pdf") {

            const frame = document.createElement("iframe");

            frame.src = evidencePreviewUrl;

            frame.title = "Private evidence PDF preview";

            frame.className =
                "admin-evidence-preview-pdf";

            evidencePreview.appendChild(frame);

        }

        // IMAGE PREVIEW

        else {

            const image = document.createElement("img");

            image.src = evidencePreviewUrl;

            image.alt =
                `Evidence submitted for ${evidence.property_name}`;

            image.className =
                "admin-evidence-preview-image";

            evidencePreview.appendChild(image);

        }


        evidenceModalTitle.textContent =
            evidence.original_filename;

        evidenceModalInfo.textContent =
            `${evidence.property_name} · ${getEvidenceTypeLabel(evidence.evidence_type)} · ${formatEvidenceSize(evidence.file_size)}`;


        evidenceDownload.href = evidencePreviewUrl;

        evidenceDownload.download =
            evidence.original_filename;


        evidenceModal.hidden = false;

        evidenceMessage.textContent =
            `Evidence ${evidence.id} opened securely.`;


    } catch(error) {

        closeEvidenceModal();

        evidenceMessage.textContent = error.message;

    }

}


// CLOSE PREVIEW

function closeEvidenceModal() {

    evidenceModal.hidden = true;

    evidencePreview.replaceChildren();

    evidenceDownload.removeAttribute("href");

    evidenceDownload.removeAttribute("download");


    if (evidencePreviewUrl) {

        URL.revokeObjectURL(evidencePreviewUrl);

        evidencePreviewUrl = null;

    }

}


// CLOSE BUTTON

document.querySelector(
    "#close-evidence-modal"
).addEventListener("click", closeEvidenceModal);


// CLOSE WHEN BACKGROUND IS CLICKED

evidenceModal.addEventListener("click", function(event) {

    if (event.target === evidenceModal) {

        closeEvidenceModal();

    }

});


// CLOSE USING ESCAPE

document.addEventListener("keydown", function(event) {

    if (
        event.key === "Escape" &&
        !evidenceModal.hidden
    ) {

        closeEvidenceModal();

    }

});


// ==================================================
// 12. RENDER EVIDENCE CARDS
// ==================================================

function renderAdminEvidence() {

    evidenceList.replaceChildren();

    const selectedStatus = evidenceStatusFilter.value;

    const selectedType = evidenceTypeFilter.value;


    const filteredEvidence = allAdminEvidence.filter(
        function(item) {

            const matchesStatus =
                !selectedStatus ||
                item.review_status === selectedStatus;

            const matchesType =
                !selectedType ||
                item.evidence_type === selectedType;

            return matchesStatus && matchesType;

        }
    );


    if (filteredEvidence.length === 0) {

        evidenceList.textContent =
            "No evidence records match the selected filters.";

        return;

    }


    filteredEvidence.forEach(function(evidence) {

        const card = document.createElement("article");

        card.className = "admin-evidence-card";


        // Evidence category
        const heading = createAdminText(
            "h3",
            getEvidenceTypeLabel(evidence.evidence_type)
        );


        // Property
        const property = createAdminText(
            "p",
            `Property: ${evidence.property_name}`
        );


        const propertyId = createAdminText(
            "p",
            `Property ID: ${evidence.property_id}`
        );


        // Host
        const owner = createAdminText(
            "p",
            `Submitted by: ${evidence.owner_name}`
        );


        const email = createAdminText(
            "p",
            `Owner email: ${evidence.owner_email}`
        );


        // File metadata
        const filename = createAdminText(
            "p",
            `File: ${evidence.original_filename}`
        );


        const size = createAdminText(
            "p",
            `Size: ${formatEvidenceSize(evidence.file_size)}`
        );


        const uploaded = createAdminText(
            "p",
            `Uploaded: ${formatUserDate(evidence.uploaded_at)}`
        );


        // Review status
        const badges = document.createElement("div");

        badges.className = "admin-user-badges";

        badges.appendChild(
            createStatusBadge(evidence.review_status)
        );


// ================================================
// EVIDENCE CARD ACTIONS
// ================================================
const cardActions = document.createElement("div");

cardActions.className =
    "admin-evidence-card-actions";


// View evidence button
const previewButton = document.createElement("button");

previewButton.type = "button";
previewButton.className = "admin-secondary-button";
previewButton.textContent = "View evidence";

previewButton.addEventListener("click", function() {
    openAdminEvidence(evidence);
});


// StayTrust AI button
const analysisButton = document.createElement("button");

analysisButton.type = "button";
analysisButton.className = "admin-primary-button";
analysisButton.textContent = "Analyze with StayTrust AI";


// Analysis panel
const analysisPanel = document.createElement("section");

analysisPanel.className = "admin-evidence-analysis";
analysisPanel.hidden = true;


analysisButton.addEventListener("click", async function() {

    analysisButton.disabled = true;
    analysisButton.textContent = "Analyzing...";

    analysisPanel.hidden = false;
    analysisPanel.replaceChildren();

    const loading = document.createElement("p");
    loading.textContent = "StayTrust is analyzing the evidence...";

    analysisPanel.appendChild(loading);

    try {

        const result = await apiRequest(
            "/admin/staytrust/analyze",
            {
                method: "POST",
                body: JSON.stringify({
                    evidence_id: evidence.id
                })
            }
        );

        analysisPanel.replaceChildren();

        const heading = document.createElement("h4");
        heading.textContent = "StayTrust AI Screening Results";

        const summary = document.createElement("p");
        summary.textContent = result.summary;

        const readability = document.createElement("p");
        readability.textContent =
            `Readability: ${result.readability_status}`;

        const category = document.createElement("p");
        category.textContent =
            `Category assessment: ${result.category_assessment}`;

        const suggested = document.createElement("p");
        suggested.textContent =
            `Suggested category: ${result.suggested_category || "Not determined"}`;

        analysisPanel.append(
            heading,
            summary,
            readability,
            category,
            suggested
        );


        // Duplicate records
        if (result.duplicate_evidence_ids?.length) {

            const duplicateHeading = document.createElement("h5");
            duplicateHeading.textContent = "Duplicate evidence records";

            const list = document.createElement("ul");

            result.duplicate_evidence_ids.forEach(function(id) {
                const item = document.createElement("li");
                item.textContent = `Evidence ID: ${id}`;
                list.appendChild(item);
            });

            analysisPanel.append(duplicateHeading, list);
        }


        // Missing categories
        if (result.missing_categories?.length) {

            const missingHeading = document.createElement("h5");
            missingHeading.textContent = "Missing evidence categories";

            const list = document.createElement("ul");

            result.missing_categories.forEach(function(value) {
                const item = document.createElement("li");
                item.textContent = value.replaceAll("_", " ");
                list.appendChild(item);
            });

            analysisPanel.append(missingHeading, list);
        }


        // Inconsistencies
        if (result.inconsistency_flags?.length) {

            const flagHeading = document.createElement("h5");
            flagHeading.textContent = "Inconsistency flags";

            const list = document.createElement("ul");

            result.inconsistency_flags.forEach(function(flag) {
                const item = document.createElement("li");
                item.textContent = flag;
                list.appendChild(item);
            });

            analysisPanel.append(flagHeading, list);
        }


        // Screening issues
        if (result.issues?.length) {

            const issueHeading = document.createElement("h5");
            issueHeading.textContent = "Screening observations";

            const list = document.createElement("ul");

            result.issues.forEach(function(issue) {
                const item = document.createElement("li");

                item.textContent =
                    `[${issue.severity.toUpperCase()}] ${issue.message}`;

                list.appendChild(item);
            });

            analysisPanel.append(issueHeading, list);
        }


        // Administrator warning
        const manualReview = document.createElement("p");

        manualReview.textContent =
            "Manual administrator review is required. AI screening does not make the final verification decision.";

        analysisPanel.appendChild(manualReview);

        analysisButton.textContent = "Re-analyze evidence";

    } catch (error) {

        analysisPanel.replaceChildren();

        const errorMessage = document.createElement("p");
        errorMessage.textContent =
            `StayTrust analysis failed: ${error.message}`;

        analysisPanel.appendChild(errorMessage);

        analysisButton.textContent = "Retry analysis";

    } finally {

        analysisButton.disabled = false;

    }

});


cardActions.append(
    previewButton,
    analysisButton
);

        card.append(
            heading,
            property,
            propertyId,
            owner,
            email,
            filename,
            size,
            uploaded,
            badges,
            cardActions,
            analysisPanel
        );


        // Previous review note
        if (evidence.review_note) {

            const previousNote = createAdminText(
                "p",
                `Review note: ${evidence.review_note}`
            );

            card.appendChild(previousNote);

        }


        // Pending evidence can be reviewed.
        if (evidence.review_status === "pending") {

            const reviewForm = createEvidenceReviewForm(
                evidence
            );

            card.appendChild(reviewForm);

        } else {

            const reviewed = createAdminText(
                "p",
                `Reviewed: ${formatUserDate(evidence.reviewed_at)}`
            );

            card.appendChild(reviewed);

        }


        evidenceList.appendChild(card);

    });

}


// EVIDENCE FILTERS

evidenceStatusFilter.addEventListener(
    "change",
    renderAdminEvidence
);


evidenceTypeFilter.addEventListener(
    "change",
    renderAdminEvidence
);


// REFRESH EVIDENCE

refreshEvidenceButton.addEventListener(
    "click",
    loadAdminEvidence
);


// ==================================================
// 13. ADMIN SESSION MANAGEMENT
// ==================================================

function handleAdminSessionExpired() {

    adminToken = null;

    currentAdmin = null;

    sessionStorage.removeItem("localstay_admin_token");

    closeEvidenceModal();

    showAdminLogin();

    loginMessage.textContent =
        "Your Admin session has expired. Please log in again.";

}


// ==================================================
// 14. ADMIN LOGOUT
// ==================================================

logoutButton.addEventListener("click", function() {

    closeEvidenceModal();

    sessionStorage.removeItem("localstay_admin_token");

    adminToken = null;

    currentAdmin = null;

    allProperties = [];

    allAdminUsers = [];

    allAdminEvidence = [];

    showAdminLogin();

    loginMessage.textContent =
        "You have logged out successfully.";

});


// ==================================================
// 15. INITIALIZE ADMIN DASHBOARD
// ==================================================

async function startAdminDashboard() {

    if (!adminToken) {

        showAdminLogin();

        return;

    }

    try {

        await initializeAdminDashboard();

    } catch(error) {

        adminToken = null;

        currentAdmin = null;

        sessionStorage.removeItem("localstay_admin_token");

        showAdminLogin();

        loginMessage.textContent =
            "Please log in again. " + error.message;

    }

}

// ==================================================
// 16. BUSINESS INTELLIGENCE ASSISTANT
// ==================================================


// FORMAT BI VALUES

function formatBIValue(key, value) {

    if (value === null || value === undefined) {
        return "Not available";
    }

    if (typeof value === "number") {

        if (key.includes("value") || key.includes("amount")) {

            return new Intl.NumberFormat("en-IN", {
                style: "currency",
                currency: "INR",
                maximumFractionDigits: 2
            }).format(value);

        }

        return new Intl.NumberFormat("en-IN", {
            maximumFractionDigits: 2
        }).format(value);

    }

    return String(value);

}


// DISPLAY BI DATABASE RESULTS

function renderBIData(data) {

    biResultData.replaceChildren();

    if (!data || data.length === 0) {

        biResultData.textContent =
            "No database results were returned.";

        return;

    }

    const table = document.createElement("table");

    table.className = "admin-bi-table";

    const columns = [
        ...new Set(
            data.flatMap(row => Object.keys(row))
        )
    ];


    // Table header

    const thead = document.createElement("thead");

    const headerRow = document.createElement("tr");

    columns.forEach(function(column) {

        const th = document.createElement("th");

        th.textContent = column.replaceAll("_", " ");

        headerRow.appendChild(th);

    });

    thead.appendChild(headerRow);


    // Table body

    const tbody = document.createElement("tbody");

    data.forEach(function(row) {

        const tr = document.createElement("tr");

        columns.forEach(function(column) {

            const td = document.createElement("td");

            td.textContent = formatBIValue(
                column,
                row[column]
            );

            tr.appendChild(td);

        });

        tbody.appendChild(tr);

    });


    table.append(thead, tbody);

    biResultData.appendChild(table);

}

// ==================================================
// BI MARKDOWN RENDERER
// ==================================================


// RENDER INLINE FORMATTING SAFELY

function appendBIInline(parent, text) {

    const pattern =
        /(\*\*[^*]+\*\*|__[^_]+__|`[^`]+`|\*[^*]+\*|_[^_]+_)/g;

    let lastIndex = 0;

    let match;

    while ((match = pattern.exec(text)) !== null) {

        // Add normal text before the formatting.
        if (match.index > lastIndex) {

            parent.appendChild(
                document.createTextNode(
                    text.slice(lastIndex, match.index)
                )
            );

        }

        const token = match[0];

        let element;

        if (
            token.startsWith("**") ||
            token.startsWith("__")
        ) {

            element = document.createElement("strong");

            element.textContent = token.slice(2, -2);

        } else if (token.startsWith("`")) {

            element = document.createElement("code");

            element.textContent = token.slice(1, -1);

        } else {

            element = document.createElement("em");

            element.textContent = token.slice(1, -1);

        }

        parent.appendChild(element);

        lastIndex = pattern.lastIndex;

    }

    // Add remaining text.
    if (lastIndex < text.length) {

        parent.appendChild(
            document.createTextNode(
                text.slice(lastIndex)
            )
        );

    }

}


// SPLIT MARKDOWN TABLE CELLS

function splitBITableRow(line) {

    let cleaned = line.trim();

    if (cleaned.startsWith("|")) {
        cleaned = cleaned.slice(1);
    }

    if (cleaned.endsWith("|")) {
        cleaned = cleaned.slice(0, -1);
    }

    return cleaned
        .split("|")
        .map(cell => cell.trim());

}


// CHECK MARKDOWN TABLE SEPARATOR

function isBITableSeparator(line) {

    const cells = splitBITableRow(line);

    return (
        cells.length > 0 &&
        cells.every(cell =>
            /^:?-{3,}:?$/.test(cell)
        )
    );

}


// RENDER COMPLETE MARKDOWN RESPONSE

function renderBIMarkdown(container, markdown) {

    container.replaceChildren();

    // Normalize line endings and escaped Markdown symbols.
    const source = String(markdown || "")
        .replace(/\r\n?/g, "\n")
        .replace(/\\([\\`*{}\[\]()#+\-.!_>])/g, "$1")
        .replace(/&#x20;|&#32;/gi, " ")
        .replace(/ {2,}(?=\|)/g, "\n")
        .replace(/\|\s+\|/g, "|\n|");

    const lines = source.split("\n");

    let index = 0;


    while (index < lines.length) {

        const line = lines[index].trim();

        // Ignore empty lines.
        if (!line) {

            index++;

            continue;

        }


        // ========================================
        // 1. MARKDOWN TABLE
        // ========================================

        if (
            line.startsWith("|") &&
            index + 1 < lines.length &&
            isBITableSeparator(lines[index + 1])
        ) {

            const headers = splitBITableRow(line);

            const table = document.createElement("table");

            table.className = "admin-bi-table";


            const thead = document.createElement("thead");

            const headerRow = document.createElement("tr");


            headers.forEach(function(header) {

                const th = document.createElement("th");

                appendBIInline(th, header);

                headerRow.appendChild(th);

            });


            thead.appendChild(headerRow);

            table.appendChild(thead);


            const tbody = document.createElement("tbody");

            index += 2;


            while (
                index < lines.length &&
                lines[index].trim().startsWith("|")
            ) {

                const cells = splitBITableRow(lines[index]);

                const row = document.createElement("tr");


                headers.forEach(function(header, cellIndex) {

                    const td = document.createElement("td");

                    appendBIInline(
                        td,
                        cells[cellIndex] || ""
                    );

                    row.appendChild(td);

                });


                tbody.appendChild(row);

                index++;

            }


            table.appendChild(tbody);

            const wrapper = document.createElement("div");

            wrapper.className = "admin-bi-markdown-table-wrapper";

            wrapper.appendChild(table);

            container.appendChild(wrapper);

            continue;

        }


        // ========================================
        // 2. HEADINGS
        // ========================================

        const headingMatch = line.match(/^(#{1,4})\s+(.+)$/);

        if (headingMatch) {

            const headingLevel = Math.min(
                headingMatch[1].length + 2,
                6
            );

            const heading = document.createElement(
                `h${headingLevel}`
            );

            appendBIInline(
                heading,
                headingMatch[2]
            );

            container.appendChild(heading);

            index++;

            continue;

        }


        // ========================================
        // 3. BULLET LISTS
        // ========================================

        if (/^[-*+]\s+/.test(line)) {

            const list = document.createElement("ul");

            while (
                index < lines.length &&
                /^[-*+]\s+/.test(lines[index].trim())
            ) {

                const item = document.createElement("li");

                appendBIInline(
                    item,
                    lines[index].trim().replace(/^[-*+]\s+/, "")
                );

                list.appendChild(item);

                index++;

            }

            container.appendChild(list);

            continue;

        }


        // ========================================
        // 4. NUMBERED LISTS
        // ========================================

        if (/^\d+[.)]\s+/.test(line)) {

            const list = document.createElement("ol");

            while (
                index < lines.length &&
                /^\d+[.)]\s+/.test(lines[index].trim())
            ) {

                const item = document.createElement("li");

                appendBIInline(
                    item,
                    lines[index].trim().replace(/^\d+[.)]\s+/, "")
                );

                list.appendChild(item);

                index++;

            }

            container.appendChild(list);

            continue;

        }


        // ========================================
        // 5. BLOCKQUOTES
        // ========================================

        if (line.startsWith(">")) {

            const quote = document.createElement("blockquote");

            appendBIInline(
                quote,
                line.replace(/^>\s?/, "")
            );

            container.appendChild(quote);

            index++;

            continue;

        }


        // ========================================
        // 6. NORMAL PARAGRAPHS
        // ========================================

        const paragraph = document.createElement("p");

        const paragraphLines = [];


        while (index < lines.length) {

            const current = lines[index].trim();

            if (
                !current ||
                /^(#{1,4})\s+/.test(current) ||
                /^[-*+]\s+/.test(current) ||
                /^\d+[.)]\s+/.test(current) ||
                current.startsWith(">")
            ) {

                break;

            }

            if (
                current.startsWith("|") &&
                index + 1 < lines.length &&
                isBITableSeparator(lines[index + 1])
            ) {

                break;

            }

            paragraphLines.push(current);

            index++;

        }


        appendBIInline(
            paragraph,
            paragraphLines.join(" ")
        );

        container.appendChild(paragraph);

    }

}
// DISPLAY COMPLETE BI RESPONSE

function renderBIResult(result) {

    biResultPanel.hidden = false;

    biResultTitle.textContent = String(result.title || "")
    .replace(/^#{1,6}\s*/, "");

    // Use textContent so generated AI content is never
    // interpreted as executable HTML.

    renderBIMarkdown(biResultAnswer,result.answer);


    // Database results

    renderBIData(result.data);


    // Source tables

    biResultSources.textContent =
        result.source_tables.length
            ? result.source_tables.join(", ")
            : "No database query executed.";


    // Analytical limitations

    biResultLimitations.replaceChildren();

    result.limitations.forEach(function(limitation) {

        const item = document.createElement("li");

        item.textContent = limitation;

        biResultLimitations.appendChild(item);

    });

}


// SUBMIT BI QUESTION

biQuestionForm.addEventListener(
    "submit",
    async function(event) {

        event.preventDefault();

        const question = biQuestionInput.value.trim();

        if (question.length < 3) {

            biMessage.textContent =
                "Please enter a longer business question.";

            return;

        }


        biAskButton.disabled = true;

        biAskButton.textContent = "Analyzing...";

        biMessage.textContent =
            "LocalStay AI is analyzing your question...";

        biResultPanel.hidden = true;

        biResultData.replaceChildren();

        biResultAnswer.textContent = "";


        try {

            const result = await apiRequest(
                "/admin/bi/ask",
                {
                    method: "POST",

                    body: JSON.stringify({
                        question: question
                    })
                }
            );


            renderBIResult(result);

            biMessage.textContent =
                result.metric === "unsupported"
                    ? "This question is outside the available analytics."
                    : "Analysis completed successfully.";


        } catch(error) {

            biResultPanel.hidden = true;

            biMessage.textContent =
                `Business Intelligence error: ${error.message}`;

        } finally {

            biAskButton.disabled = false;

            biAskButton.textContent =
                "Ask LocalStay AI";

        }

    }
);


// QUICK EXAMPLE QUESTIONS

biExampleButtons.forEach(function(button) {

    button.addEventListener("click", function() {

        biQuestionInput.value =
            button.dataset.question;

        biQuestionForm.requestSubmit();

    });

});
// START APPLICATION

startAdminDashboard();
