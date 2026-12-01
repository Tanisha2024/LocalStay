
console.log("LocalStay Host Dashboard loaded.");

// ========================================
// 1. API CONFIGURATION
// ========================================

const API_BASE = "http://127.0.0.1:8000/api";

let accessToken = sessionStorage.getItem("localstay_host_token");
let currentUser = null;
let currentProperties = [];
let currentRooms = [];
let currentEvidence = [];

// ========================================
// 2. HTML ELEMENTS
// ========================================

const loginPanel = document.querySelector("#login-panel");
const dashboardPanel = document.querySelector("#dashboard-panel");
const loginForm = document.querySelector("#login-form");
const loginMessage = document.querySelector("#login-message");
const logoutButton = document.querySelector("#logout-button");

const hostWelcome = document.querySelector("#host-welcome");
const hostEmailDisplay = document.querySelector("#host-email-display");

const propertySelect = document.querySelector("#property-select");
const propertyMessage = document.querySelector("#property-message");

const roomsList = document.querySelector("#rooms-list");
const roomCount = document.querySelector("#room-count");
const roomsMessage = document.querySelector("#rooms-message");

const addRoomForm = document.querySelector("#add-room-form");
const addRoomButton = document.querySelector("#add-room-button");
const addRoomMessage = document.querySelector("#add-room-message");

const bookingsList = document.querySelector("#bookings-list");
const bookingCount = document.querySelector("#booking-count");
const bookingsMessage = document.querySelector("#bookings-message");

// StayTrust elements.
// These are optional until the HTML section is added.

const stayTrustSection = document.querySelector("#staytrust-section");
const stayTrustStatuses = document.querySelector("#staytrust-statuses");
const stayTrustListingStatus = document.querySelector("#staytrust-listing-status");
const evidenceHistory = document.querySelector("#evidence-history");
const evidenceUploadForm = document.querySelector("#staytrust-upload-form");
const evidenceTypeSelect = document.querySelector("#evidence-type");
const evidenceFileInput = document.querySelector("#evidence-file");
const evidenceUploadButton = document.querySelector("#evidence-upload-button");
const evidenceUploadMessage = document.querySelector("#evidence-upload-message");

// ========================================
// 3. API REQUEST HELPER
// ========================================

async function apiRequest(endpoint, options = {}) {

    const headers = {
        ...options.headers
    };

    if (accessToken) {
        headers.Authorization = `Bearer ${accessToken}`;
    }

    // Do not manually set Content-Type for FormData.
    // The browser must generate its multipart boundary.
    if (
        options.body &&
        !(options.body instanceof FormData)
    ) {
        headers["Content-Type"] = "application/json";
    }

    const response = await fetch(`${API_BASE}${endpoint}`, {
        ...options,
        headers
    });

    const data = await response.json().catch(() => null);

    if (!response.ok) {

        let message = `Request failed: ${response.status}`;

        if (Array.isArray(data?.detail)) {
            message = data.detail.map(error => error.msg).join(", ");
        } else if (data?.detail) {
            message = data.detail;
        }

        throw new Error(message);
    }

    return data;
}

// ========================================
// 4. SHOW LOGIN OR DASHBOARD
// ========================================

function showLogin() {

    loginPanel.hidden = false;
    dashboardPanel.hidden = true;
    logoutButton.hidden = true;
}

function showDashboard() {

    loginPanel.hidden = true;
    dashboardPanel.hidden = false;
    logoutButton.hidden = false;
}

// ========================================
// 5. HOST LOGIN
// ========================================

loginForm.addEventListener("submit", async function (event) {

    event.preventDefault();

    loginMessage.textContent = "Logging in...";

    const email = document.querySelector("#host-email").value.trim();
    const password = document.querySelector("#host-password").value;

    try {

        const result = await apiRequest("/auth/login", {
            method: "POST",
            body: JSON.stringify({
                email,
                password
            })
        });

        accessToken = result.access_token;

        sessionStorage.setItem(
            "localstay_host_token",
            accessToken
        );

        await initializeDashboard();

        loginForm.reset();

    } catch (error) {

        accessToken = null;
        sessionStorage.removeItem("localstay_host_token");

        loginMessage.textContent = error.message;
    }
});

// ========================================
// 6. VERIFY CURRENT OWNER
// ========================================

async function initializeDashboard() {

    try {

        currentUser = await apiRequest("/auth/me");

        if (currentUser.role !== "owner") {
            throw new Error(
                "This dashboard is only available to property owners."
            );
        }

        hostWelcome.textContent =
            `Welcome, ${currentUser.full_name}`;

        hostEmailDisplay.textContent = currentUser.email;

        showDashboard();

        await loadHostProperties();
        await loadHostBookings();

    } catch (error) {

        accessToken = null;
        currentUser = null;

        sessionStorage.removeItem("localstay_host_token");

        showLogin();

        throw error;
    }
}

// ========================================
// 7. LOAD HOST PROPERTIES
// ========================================

async function loadHostProperties() {

    propertyMessage.textContent = "Loading your properties...";

    try {

        currentProperties = await apiRequest("/host/properties");

        propertySelect.replaceChildren();

        if (currentProperties.length === 0) {

            propertyMessage.textContent =
                "You don't have any properties assigned yet.";

            const option = document.createElement("option");
            option.value = "";
            option.textContent = "No properties available";

            propertySelect.appendChild(option);

            roomsList.textContent = "No properties to display.";
            roomCount.textContent = "0 rooms";

            resetStayTrustDisplay();

            return;
        }

        const firstOption = document.createElement("option");

        firstOption.value = "";
        firstOption.textContent = "Select a property";

        propertySelect.appendChild(firstOption);

        currentProperties.forEach(function (property) {

            const option = document.createElement("option");

            option.value = property.slug;
            option.textContent = property.name;

            propertySelect.appendChild(option);
        });

        propertyMessage.textContent =
            `${currentProperties.length} properties found.`;

    } catch (error) {

        propertyMessage.textContent = error.message;
    }
}

// ========================================
// 8. PROPERTY SELECTION
// ========================================

propertySelect.addEventListener("change", function () {

    loadHostRooms();
    loadHostEvidence();
});

// ========================================
// 9. LOAD ROOMS
// ========================================

async function loadHostRooms() {

    const slug = propertySelect.value;

    currentRooms = [];
    roomsList.replaceChildren();
    roomsMessage.textContent = "";

    if (!slug) {

        roomsList.textContent = "Please select a property.";
        roomCount.textContent = "0 rooms";

        return;
    }

    roomsList.textContent = "Loading room inventory...";

    try {

        currentRooms = await apiRequest(
            `/host/properties/${encodeURIComponent(slug)}/rooms`
        );

        roomCount.textContent = `${currentRooms.length} rooms`;

        renderRooms();

    } catch (error) {

        roomsList.textContent = "Unable to load room inventory.";
        roomsMessage.textContent = error.message;
    }
}

// ========================================
// 10. CURRENCY FORMATTER
// ========================================

function formatINR(amount) {

    return new Intl.NumberFormat("en-IN", {
        style: "currency",
        currency: "INR",
        maximumFractionDigits: 0
    }).format(Number(amount));
}

// ========================================
// 11. CREATE EDITABLE ROOM FIELD
// ========================================

function createEditField(labelText, name, value, type = "text") {

    const wrapper = document.createElement("label");

    wrapper.textContent = labelText;

    const input = document.createElement("input");

    input.name = name;
    input.type = type;
    input.value = value;

    if (type === "number") {

        input.min = name === "max_guests" ? "1" : "0";
        input.step = name === "max_guests" ? "1" : "0.01";
    }

    input.required = true;

    wrapper.appendChild(input);

    return wrapper;
}

// ========================================
// 12. DISPLAY ROOM INVENTORY
// ========================================

function renderRooms() {

    roomsList.replaceChildren();

    if (currentRooms.length === 0) {

        roomsList.textContent =
            "No rooms have been added to this property yet.";

        return;
    }

    currentRooms.forEach(function (room) {

        const card = document.createElement("article");
        card.className = "host-room-card";

        const heading = document.createElement("h3");
        heading.textContent = room.room_name;

        const type = document.createElement("p");
        type.textContent = `Type: ${room.room_type}`;

        const capacity = document.createElement("p");
        capacity.textContent = `Maximum guests: ${room.max_guests}`;

        const price = document.createElement("p");
        price.className = "host-room-price";
        price.textContent = `${formatINR(room.nightly_rate)} / night`;

        const cleaning = document.createElement("p");
        cleaning.textContent =
            `Cleaning fee: ${formatINR(room.cleaning_fee)}`;

        const platform = document.createElement("p");
        platform.textContent =
            `Platform fee: ${formatINR(room.platform_fee)}`;

        const status = document.createElement("span");

        status.className = room.is_active
            ? "host-room-status"
            : "host-room-status inactive";

        status.textContent = room.is_active ? "Active" : "Inactive";

        const editButton = document.createElement("button");

        editButton.type = "button";
        editButton.className = "host-primary-button";
        editButton.textContent = "Edit room";

        const editForm = createEditForm(room);

        editForm.hidden = true;

        editButton.addEventListener("click", function () {

            editForm.hidden = !editForm.hidden;

            editButton.textContent = editForm.hidden
                ? "Edit room"
                : "Close editor";
        });

        card.append(
            heading,
            type,
            capacity,
            price,
            cleaning,
            platform,
            status,
            editButton,
            editForm
        );

        roomsList.appendChild(card);
    });
}

// ========================================
// 13. CREATE ROOM EDIT FORM
// ========================================

function createEditForm(room) {

    const form = document.createElement("form");
    form.className = "host-edit-form";

    const fields = [
        createEditField("Room name", "room_name", room.room_name),
        createEditField("Room type", "room_type", room.room_type),
        createEditField("Maximum guests", "max_guests", room.max_guests, "number"),
        createEditField("Nightly rate", "nightly_rate", room.nightly_rate, "number"),
        createEditField("Cleaning fee", "cleaning_fee", room.cleaning_fee, "number"),
        createEditField("Platform fee", "platform_fee", room.platform_fee, "number")
    ];

    fields.forEach(field => form.appendChild(field));

    const activeLabel = document.createElement("label");

    const activeCheckbox = document.createElement("input");

    activeCheckbox.type = "checkbox";
    activeCheckbox.name = "is_active";
    activeCheckbox.checked = room.is_active;

    activeLabel.append(
        activeCheckbox,
        document.createTextNode(" Room is active")
    );

    form.appendChild(activeLabel);

    const actions = document.createElement("div");
    actions.className = "host-edit-actions";

    const saveButton = document.createElement("button");

    saveButton.type = "submit";
    saveButton.className = "host-primary-button";
    saveButton.textContent = "Save changes";

    const cancelButton = document.createElement("button");

    cancelButton.type = "button";
    cancelButton.className =
        "host-primary-button host-secondary-button";

    cancelButton.textContent = "Cancel";

    cancelButton.addEventListener("click", function () {
        form.hidden = true;
    });

    actions.append(saveButton, cancelButton);
    form.appendChild(actions);

    form.addEventListener("submit", async function (event) {

        event.preventDefault();

        saveButton.disabled = true;
        saveButton.textContent = "Saving...";

        const data = {
            room_name: form.elements.room_name.value.trim(),
            room_type: form.elements.room_type.value.trim(),
            max_guests: Number(form.elements.max_guests.value),
            nightly_rate: Number(form.elements.nightly_rate.value),
            cleaning_fee: Number(form.elements.cleaning_fee.value),
            platform_fee: Number(form.elements.platform_fee.value),
            is_active: activeCheckbox.checked
        };

        try {

            await apiRequest(`/host/rooms/${room.id}`, {
                method: "PATCH",
                body: JSON.stringify(data)
            });

            roomsMessage.textContent =
                "Room updated successfully.";

            await loadHostRooms();

        } catch (error) {

            roomsMessage.textContent = error.message;

            saveButton.disabled = false;
            saveButton.textContent = "Save changes";
        }
    });

    return form;
}

// ========================================
// 14. ADD A NEW ROOM
// ========================================

addRoomForm.addEventListener("submit", async function (event) {

    event.preventDefault();

    const slug = propertySelect.value;

    if (!slug) {

        addRoomMessage.textContent =
            "Please select a property first.";

        return;
    }

    addRoomButton.disabled = true;
    addRoomButton.textContent = "Adding room...";

    const roomData = {

        room_name: document.querySelector("#room-name").value.trim(),

        room_type: document.querySelector("#room-type").value.trim(),

        max_guests: Number(
            document.querySelector("#room-guests").value
        ),

        nightly_rate: Number(
            document.querySelector("#room-price").value
        ),

        cleaning_fee: Number(
            document.querySelector("#room-cleaning").value
        ),

        platform_fee: Number(
            document.querySelector("#room-platform").value
        )
    };

    try {

        const newRoom = await apiRequest(
            `/host/properties/${encodeURIComponent(slug)}/rooms`,
            {
                method: "POST",
                body: JSON.stringify(roomData)
            }
        );

        addRoomMessage.textContent =
            `${newRoom.room_name} added successfully.`;

        addRoomForm.reset();

        await loadHostRooms();

    } catch (error) {

        addRoomMessage.textContent = error.message;

    } finally {

        addRoomButton.disabled = false;
        addRoomButton.textContent = "Add room";
    }
});

// ========================================
// 15. STAYTRUST - RESET DISPLAY
// ========================================

function resetStayTrustDisplay() {

    currentEvidence = [];

    if (stayTrustStatuses) {
        stayTrustStatuses.replaceChildren();
        stayTrustStatuses.textContent = "Select a property to view verification.";
    }

    if (stayTrustListingStatus) {
        stayTrustListingStatus.textContent = "";
    }

    if (evidenceHistory) {
        evidenceHistory.replaceChildren();
        evidenceHistory.textContent = "No property selected.";
    }

    if (evidenceUploadMessage) {
        evidenceUploadMessage.textContent = "";
    }

    if (evidenceUploadForm) {
        evidenceUploadForm.reset();
    }
}

// ========================================
// 16. STAYTRUST - LOAD EVIDENCE
// ========================================

async function loadHostEvidence() {

    const slug = propertySelect.value;

    resetStayTrustDisplay();

    if (!slug) {
        return;
    }

    if (!stayTrustSection) {
        console.warn(
            "StayTrust HTML section not found. Add the required HTML section."
        );
        return;
    }

    stayTrustSection.hidden = false;

    if (stayTrustStatuses) {
        stayTrustStatuses.textContent = "Loading verification status...";
    }

    if (evidenceHistory) {
        evidenceHistory.textContent = "Loading evidence history...";
    }

    try {

        // Find the selected property using its slug.
        const property = currentProperties.find(
            item => item.slug === slug
        );

        if (!property) {
            throw new Error("Selected property was not found.");
        }

        const result = await apiRequest(
            `/host/properties/${property.id}/evidence`
        );

        renderStayTrust(result);

    } catch (error) {

        if (stayTrustStatuses) {
            stayTrustStatuses.textContent =
                `Unable to load verification status: ${error.message}`;
        }

        if (evidenceHistory) {
            evidenceHistory.textContent =
                "Unable to load evidence history.";
        }
    }
}

// ========================================
// 17. STAYTRUST - DISPLAY STATUS
// ========================================

function renderStayTrust(result) {

    if (stayTrustStatuses) {
        stayTrustStatuses.replaceChildren();
    }

    if (stayTrustListingStatus) {

        stayTrustListingStatus.textContent =
            `Listing status: ${formatStatus(result.listing_status)}`;
    }

    const statusFields = [
        {
            key: "owner_identity_status",
            label: "Owner identity"
        },
        {
            key: "contact_status",
            label: "Contact verification"
        },
        {
            key: "address_status",
            label: "Address verification"
        },
        {
            key: "photo_review_status",
            label: "Property photos"
        }
    ];

    statusFields.forEach(function (field) {

        const row = document.createElement("p");

        const label = document.createElement("strong");

        label.textContent = `${field.label}: `;

        const value = document.createElement("span");

        value.textContent = formatStatus(
            result[field.key]
        );

        value.className =
            `staytrust-status ${result[field.key] || "not_reviewed"}`;

        row.append(label, value);

        if (stayTrustStatuses) {
            stayTrustStatuses.appendChild(row);
        }
    });

    currentEvidence = result.evidence || [];

    renderEvidenceHistory(currentEvidence);
}

// ========================================
// 18. STAYTRUST - FORMAT STATUS
// ========================================

function formatStatus(status) {

    if (!status) {
        return "Not reviewed";
    }

    return status
        .replaceAll("_", " ")
        .replace(/\b\w/g, letter => letter.toUpperCase());
}

// ========================================
// 19. STAYTRUST - EVIDENCE HISTORY
// ========================================

function renderEvidenceHistory(evidenceItems) {

    if (!evidenceHistory) {
        return;
    }

    evidenceHistory.replaceChildren();

    if (!evidenceItems || evidenceItems.length === 0) {

        evidenceHistory.textContent =
            "No evidence has been submitted for this property yet.";

        return;
    }

    evidenceItems.forEach(function (item) {

        const card = document.createElement("article");

        card.className = "staytrust-evidence-card";

        const heading = document.createElement("h4");

        heading.textContent = formatStatus(item.evidence_type);

        const filename = document.createElement("p");

        filename.textContent =
            `File: ${item.original_filename}`;

        const status = document.createElement("p");

        status.textContent =
            `Review status: ${formatStatus(item.review_status)}`;

        const uploaded = document.createElement("p");

        uploaded.textContent =
            `Uploaded: ${formatDateTime(item.uploaded_at)}`;

        card.append(
            heading,
            filename,
            status,
            uploaded
        );

        if (item.review_note) {

            const note = document.createElement("p");

            note.textContent =
                `Admin note: ${item.review_note}`;

            card.appendChild(note);
        }

        evidenceHistory.appendChild(card);
    });
}

// ========================================
// 20. STAYTRUST - DATE FORMAT
// ========================================

function formatDateTime(value) {

    if (!value) {
        return "Not available";
    }

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) {
        return "Not available";
    }

    return new Intl.DateTimeFormat("en-IN", {
        dateStyle: "medium",
        timeStyle: "short"
    }).format(date);
}

// ========================================
// 21. STAYTRUST - UPLOAD EVIDENCE
// ========================================

if (evidenceUploadForm) {

    evidenceUploadForm.addEventListener(
        "submit",
        async function (event) {

            event.preventDefault();

            const slug = propertySelect.value;

            if (!slug) {

                evidenceUploadMessage.textContent =
                    "Please select a property first.";

                return;
            }

            const property = currentProperties.find(
                item => item.slug === slug
            );

            if (!property) {

                evidenceUploadMessage.textContent =
                    "Selected property was not found.";

                return;
            }

            const evidenceType = evidenceTypeSelect.value;
            const file = evidenceFileInput.files[0];

            if (!evidenceType) {

                evidenceUploadMessage.textContent =
                    "Please select an evidence type.";

                return;
            }

            if (!file) {

                evidenceUploadMessage.textContent =
                    "Please select a file.";

                return;
            }

            const allowedTypes = [
                "application/pdf",
                "image/jpeg",
                "image/png",
                "image/webp"
            ];

            if (!allowedTypes.includes(file.type)) {

                evidenceUploadMessage.textContent =
                    "Only PDF, JPEG, PNG and WEBP files are allowed.";

                return;
            }

            if (
                evidenceType === "property_photo" &&
                !file.type.startsWith("image/")
            ) {

                evidenceUploadMessage.textContent =
                    "Property photos must be image files.";

                return;
            }

            const maximumSize = 5 * 1024 * 1024;

            if (file.size > maximumSize) {

                evidenceUploadMessage.textContent =
                    "File size must not exceed 5 MB.";

                return;
            }

            const formData = new FormData();

            formData.append("evidence_type", evidenceType);
            formData.append("file", file);

            evidenceUploadButton.disabled = true;

            evidenceUploadButton.textContent = "Uploading...";

            evidenceUploadMessage.textContent =
                "Uploading evidence securely...";

            try {

                const result = await apiRequest(
                    `/host/properties/${property.id}/evidence`,
                    {
                        method: "POST",
                        body: formData
                    }
                );

                evidenceUploadMessage.textContent =
                    result.message || "Evidence uploaded successfully.";

                evidenceUploadForm.reset();

                await loadHostEvidence();

            } catch (error) {

                evidenceUploadMessage.textContent =
                    `Upload failed: ${error.message}`;

            } finally {

                evidenceUploadButton.disabled = false;

                evidenceUploadButton.textContent =
                    "Upload evidence";
            }
        }
    );
}

// ========================================
// 22. HOST BOOKING MANAGEMENT
// ========================================

async function loadHostBookings() {

    bookingsMessage.textContent = "";

    bookingsList.textContent = "Loading bookings...";

    try {

        const bookings = await apiRequest("/host/bookings");

        bookingCount.textContent =
            `${bookings.length} bookings`;

        renderBookings(bookings);

    } catch (error) {

        bookingsList.textContent = "Unable to load bookings.";

        bookingsMessage.textContent = error.message;
    }
}

// ========================================
// 23. DISPLAY BOOKINGS
// ========================================

function renderBookings(bookings) {

    bookingsList.replaceChildren();

    if (bookings.length === 0) {

        const emptyMessage = document.createElement("p");

        emptyMessage.textContent =
            "No booking requests yet. New guest reservations will appear here.";

        bookingsList.appendChild(emptyMessage);

        return;
    }

    bookings.forEach(function (booking) {

        const card = document.createElement("article");

        card.className = "host-booking-card";

        const heading = document.createElement("h3");
        heading.textContent = booking.property_name;

        const reference = document.createElement("p");

        reference.className = "host-booking-reference";

        reference.textContent =
            `Booking reference: ${booking.booking_reference}`;

        const guest = document.createElement("p");

        guest.textContent = `Guest: ${booking.guest_name}`;

        const email = document.createElement("p");

        email.textContent = `Email: ${booking.guest_email}`;

        const room = document.createElement("p");

        room.textContent = `Room: ${booking.room_name}`;

        const dates = document.createElement("p");

        dates.textContent =
            `Check-in: ${booking.check_in} | Check-out: ${booking.check_out}`;

        const guests = document.createElement("p");

        guests.textContent =
            `Guests: ${booking.guest_count} | Nights: ${booking.nights}`;

        const price = document.createElement("p");

        price.className = "host-booking-total";

        price.textContent = formatINR(booking.total_amount);

        const status = document.createElement("span");

        status.className =
            `host-booking-status ${booking.status}`;

        status.textContent = booking.status.toUpperCase();

        card.append(
            heading,
            reference,
            guest,
            email,
            room,
            dates,
            guests,
            price,
            status
        );

        if (booking.status === "requested") {

            const actions = document.createElement("div");

            actions.className = "host-booking-actions";

            const confirmButton = document.createElement("button");

            confirmButton.type = "button";
            confirmButton.className = "host-primary-button";
            confirmButton.textContent = "Confirm booking";

            confirmButton.addEventListener("click", function () {

                updateBookingStatus(booking.id, "confirmed");
            });

            const rejectButton = document.createElement("button");

            rejectButton.type = "button";

            rejectButton.className =
                "host-primary-button host-secondary-button";

            rejectButton.textContent = "Reject booking";

            rejectButton.addEventListener("click", function () {

                updateBookingStatus(booking.id, "rejected");
            });

            actions.append(confirmButton, rejectButton);

            card.appendChild(actions);
        }

        bookingsList.appendChild(card);
    });
}

// ========================================
// 24. CONFIRM OR REJECT BOOKING
// ========================================

async function updateBookingStatus(bookingId, newStatus) {

    const action = newStatus === "confirmed"
        ? "confirm"
        : "reject";

    const approved = window.confirm(
        `Are you sure you want to ${action} this booking?`
    );

    if (!approved) {
        return;
    }

    bookingsMessage.textContent = "Updating booking...";

    try {

        await apiRequest(
            `/host/bookings/${bookingId}/status`,
            {
                method: "PATCH",
                body: JSON.stringify({
                    status: newStatus
                })
            }
        );

        bookingsMessage.textContent =
            `Booking ${newStatus} successfully.`;

        await loadHostBookings();

    } catch (error) {

        bookingsMessage.textContent = error.message;
    }
}

// ========================================
// 25. LOGOUT
// ========================================

logoutButton.addEventListener("click", function () {

    sessionStorage.removeItem("localstay_host_token");

    accessToken = null;
    currentUser = null;
    currentProperties = [];
    currentRooms = [];
    currentEvidence = [];

    showLogin();

    loginMessage.textContent =
        "You have logged out successfully.";
});

// ========================================
// 26. INITIALIZE DASHBOARD
// ========================================

async function startDashboard() {

    if (!accessToken) {

        showLogin();

        return;
    }

    try {

        await initializeDashboard();

    } catch (error) {

        loginMessage.textContent =
            "Please log in again. " + error.message;
    }
}

startDashboard();
