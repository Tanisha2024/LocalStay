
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
// Add Property form elements
const addPropertyForm = document.querySelector("#add-property-form");
const addPropertyButton = document.querySelector("#add-property-button");
const addPropertyMessage = document.querySelector("#add-property-message");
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

async function loadHostProperties(selectedSlug=""){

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
        // Automatically select a newly created property.
if (selectedSlug) {

    const propertyExists = currentProperties.some(
        property => property.slug === selectedSlug
    );

    if (propertyExists) {

        propertySelect.value = selectedSlug;

        // Load its rooms and StayTrust information.
        propertySelect.dispatchEvent(new Event("change"));
    }
}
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
// ADD A NEW PROPERTY
// ========================================

addPropertyForm.addEventListener("submit", async function (event) {

    event.preventDefault();

    addPropertyMessage.textContent = "";

    const formData = new FormData(addPropertyForm);

    // Collect selected existing amenity IDs.
    const selectedAmenities = [
        ...addPropertyForm.querySelectorAll(
            'input[name="amenity_ids"]:checked'
        )
    ].map(input => Number(input.value));

    // Prepare the request for FastAPI.
    const propertyData = {

        name: formData.get("name").trim(),

        city: formData.get("city").trim(),

        state: formData.get("state").trim(),

        locality: formData.get("locality").trim(),

        property_type: formData.get("property_type"),

        description: formData.get("description").trim(),

        price_per_night: Number(
            formData.get("price_per_night")
        ),

        cleaning_fee: Number(
            formData.get("cleaning_fee") || 0
        ),

        platform_fee: Number(
            formData.get("platform_fee") || 0
        ),

        max_guests: Number(
            formData.get("max_guests")
        ),

        bedrooms: Number(
            formData.get("bedrooms")
        ),

        bathrooms: Number(
            formData.get("bathrooms")
        ),

        check_in_time: formData.get("check_in_time"),

        check_out_time: formData.get("check_out_time"),

        cancellation_policy: formData.get("cancellation_policy"),

        image_url: formData.get("image_url").trim() || null,

        amenity_ids: selectedAmenities,

        step_free_entrance: formData.get("step_free_entrance"),

        lift_available: formData.get("lift_available"),

        wheelchair_accessible_room:
            formData.get("wheelchair_accessible_room"),

        accessible_bathroom:
            formData.get("accessible_bathroom"),

        accessible_parking:
            formData.get("accessible_parking")
    };

    addPropertyButton.disabled = true;
    addPropertyButton.textContent = "Submitting property...";

    try {

        // Send property information to the existing FastAPI endpoint.
        const newProperty = await apiRequest(
            "/host/properties",
            {
                method: "POST",
                body: JSON.stringify(propertyData)
            }
        );

        // Reset the form after successful creation.
        addPropertyForm.reset();

        addPropertyMessage.textContent =
            `${newProperty.name} was created successfully. ` +
            "Your property is pending admin review and is not publicly bookable yet.";

        // Refresh and automatically select the new property.
        await loadHostProperties(newProperty.slug);

    } catch (error) {

        addPropertyMessage.textContent =
            `Unable to create property: ${error.message}`;

    } finally {

        addPropertyButton.disabled = false;

        addPropertyButton.textContent =
            "Submit Property for Review";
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

// ========================================
// 27. LOCALSTAY AI HOST COPILOT
// ========================================

// Select Host Copilot elements.

const copilotForm = document.querySelector("#host-copilot-form");

const copilotTask = document.querySelector("#copilot-task");

const copilotTone = document.querySelector("#copilot-tone");

const copilotToneField = document.querySelector("#copilot-tone-field");

const copilotGuestMessageField = document.querySelector(
    "#copilot-guest-message-field"
);

const copilotGuestMessage = document.querySelector(
    "#copilot-guest-message"
);

const copilotGenerateButton = document.querySelector(
    "#copilot-generate-button"
);

const copilotMessage = document.querySelector("#copilot-message");

const copilotResultPanel = document.querySelector(
    "#copilot-result-panel"
);

const copilotResultTitle = document.querySelector(
    "#copilot-result-title"
);

const copilotResultText = document.querySelector(
    "#copilot-result-text"
);

const copilotCopyButton = document.querySelector(
    "#copilot-copy-button"
);

const copilotMissingSection = document.querySelector(
    "#copilot-missing-section"
);

const copilotMissingList = document.querySelector(
    "#copilot-missing-list"
);


// ========================================
// 28. UPDATE TASK FIELDS
// ========================================

function updateCopilotTaskFields() {

    const selectedTask = copilotTask.value;

    const isGuestReply = selectedTask === "guest_reply";

    // Show tone selection only for guest replies.
    copilotToneField.hidden = !isGuestReply;

    // Show guest message input only for guest replies.
    copilotGuestMessageField.hidden = !isGuestReply;

    // Guest message becomes mandatory for this task only.
    copilotGuestMessage.required = isGuestReply;

    if (!isGuestReply) {
        copilotGuestMessage.value = "";
    }

    // Update button text based on the selected task.
    const buttonLabels = {

        title: "✦ Generate property titles",

        description: "✦ Improve description",

        highlights: "✦ Generate property highlights",

        listing_check: "✦ Check listing completeness",

        guest_reply: "✦ Draft guest reply"

    };

    copilotGenerateButton.textContent =
        buttonLabels[selectedTask] || "✦ Generate AI suggestion";

}


// Update the interface when task changes.

copilotTask.addEventListener(
    "change",
    updateCopilotTaskFields
);


// Set the initial field visibility.

updateCopilotTaskFields();


// ========================================
// 29. FORMAT TASK TITLES
// ========================================

function getCopilotTaskTitle(task) {

    const titles = {

        title: "Suggested property titles",

        description: "Improved property description",

        highlights: "Property highlights",

        listing_check: "Listing completeness report",

        guest_reply: "Suggested guest response"

    };

    return titles[task] || "Host Copilot result";

}


// ========================================
// 30. DISPLAY COPILOT RESULT
// ========================================

function renderCopilotResult(data) {

    // Update result heading.
    copilotResultTitle.textContent =
        `${data.property_name} — ${getCopilotTaskTitle(data.task)}`;

    // Display the AI result as plain text.
    // Do not interpret generated AI content as HTML.
    copilotResultText.textContent =
        data.result || "No suggestion was returned.";

    // Handle missing information.
    copilotMissingList.replaceChildren();

    const missingInformation = Array.isArray(data.missing_information)
        ? data.missing_information
        : [];

    if (missingInformation.length > 0) {

        copilotMissingSection.hidden = false;

        missingInformation.forEach(function (item) {

            const listItem = document.createElement("li");

            listItem.textContent = item;

            copilotMissingList.appendChild(listItem);

        });

    } else {

        copilotMissingSection.hidden = true;

    }

    // Copy is useful for generated drafts, not the completeness report.
    copilotCopyButton.hidden = (
        data.task === "listing_check" ||
        !data.result
    );

    // Show the completed result.
    copilotResultPanel.hidden = false;

    copilotResultPanel.scrollIntoView({
        behavior: "smooth",
        block: "nearest"
    });

}


// ========================================
// 31. GENERATE HOST COPILOT SUGGESTION
// ========================================

copilotForm.addEventListener("submit", async function (event) {

    event.preventDefault();

    // Get the currently selected property.
    const propertySlug = propertySelect.value;

    // Get the selected AI task.
    const task = copilotTask.value;

    // Check property selection.
    if (!propertySlug) {

        copilotMessage.textContent =
            "Please select one of your properties first.";

        return;

    }

    // Prepare request data.
    const requestData = {

        property_slug: propertySlug,

        task: task

    };

    // Add guest reply details only when necessary.
    if (task === "guest_reply") {

        const guestMessage = copilotGuestMessage.value.trim();

        if (!guestMessage) {

            copilotMessage.textContent =
                "Please enter the guest's message first.";

            copilotGuestMessage.focus();

            return;

        }

        requestData.guest_message = guestMessage;

        requestData.tone = copilotTone.value;

    }

    // Update interface.
    copilotGenerateButton.disabled = true;

    copilotGenerateButton.textContent = "Working on your suggestion...";

    copilotMessage.textContent =
        "LocalStay Copilot is reviewing your property information.";

    copilotResultPanel.hidden = true;

    try {

        // apiRequest automatically attaches the logged-in host JWT.
        // The backend independently verifies property ownership.
        const data = await apiRequest(
            "/host/copilot",
            {
                method: "POST",

                body: JSON.stringify(requestData)
            }
        );

        // Display the result.
        renderCopilotResult(data);

        copilotMessage.textContent =
            `${getCopilotTaskTitle(data.task)} generated successfully.`;

        console.log("Host Copilot response:", data);

    } catch (error) {

        console.error("Host Copilot failed:", error);

        copilotMessage.textContent =
            error.message || "Unable to generate the AI suggestion.";

    } finally {

        // Restore the button.
        copilotGenerateButton.disabled = false;

        updateCopilotTaskFields();

    }

});


// ========================================
// 32. COPY GENERATED AI SUGGESTION
// ========================================

copilotCopyButton.addEventListener("click", async function () {

    const text = copilotResultText.textContent;

    if (!text.trim()) {
        return;
    }

    try {

        await navigator.clipboard.writeText(text);

        copilotMessage.textContent =
            "Suggestion copied successfully. You can now review and use it.";

        copilotCopyButton.textContent = "Copied!";

        setTimeout(() => {

            copilotCopyButton.textContent = "Copy suggestion";

        }, 1800);

    } catch (error) {

        console.error("Unable to copy suggestion:", error);

        copilotMessage.textContent =
            "Unable to copy automatically. Please select and copy the text.";

    }

});

// ========================================
// SMARTPRICE AI - HOST DASHBOARD
// ========================================

const smartPriceButton = document.querySelector(
    "#smartprice-analyze-button"
);

const smartPriceMessage = document.querySelector(
    "#smartprice-message"
);

const smartPriceResultPanel = document.querySelector(
    "#smartprice-result-panel"
);

const smartPricePropertySelect = document.querySelector(
    "#property-select"
);


// FORMAT CURRENCY

function formatSmartPriceINR(amount) {

    if (amount === null || amount === undefined) {
        return "Not available";
    }

    return new Intl.NumberFormat("en-IN", {
        style: "currency",
        currency: "INR",
        minimumFractionDigits: 0,
        maximumFractionDigits: 2
    }).format(Number(amount));

}


// FORMAT COMPARISON SCOPE

function formatSmartPriceScope(scope) {

    const labels = {
        same_city_same_type: "Same city + same property type",
        same_state_same_type: "Same state + same property type",
        same_state_all_types: "Same state + all property types",
        none: "No comparable listings"
    };

    return labels[scope] || "Not available";
}


// DISPLAY SMARTPRICE RESULTS

function renderSmartPriceResults(data) {

    document.querySelector(
        "#smartprice-current-rate"
    ).textContent = formatSmartPriceINR(
        data.current_nightly_rate
    );

    document.querySelector(
        "#smartprice-cleaning-fee"
    ).textContent = formatSmartPriceINR(
        data.cleaning_fee
    );

    document.querySelector(
        "#smartprice-platform-fee"
    ).textContent = formatSmartPriceINR(
        data.platform_fee
    );


    // Comparison information

    document.querySelector(
        "#smartprice-comparison-scope"
    ).textContent = formatSmartPriceScope(
        data.comparison_scope
    );

    document.querySelector(
        "#smartprice-same-type-count"
    ).textContent = data.same_type_comparable_count;

    document.querySelector(
        "#smartprice-comparable-count"
    ).textContent = data.comparable_count;


    // Market statistics

    document.querySelector(
        "#smartprice-market-min"
    ).textContent = formatSmartPriceINR(
        data.market_min_rate
    );

    document.querySelector(
        "#smartprice-market-median"
    ).textContent = formatSmartPriceINR(
        data.market_median_rate
    );

    document.querySelector(
        "#smartprice-market-max"
    ).textContent = formatSmartPriceINR(
        data.market_max_rate
    );


    // Suggested price range

    const suggestion = document.querySelector(
        "#smartprice-suggestion"
    );

    if (
        data.suggested_min_rate !== null &&
        data.suggested_min_rate !== undefined &&
        data.suggested_max_rate !== null &&
        data.suggested_max_rate !== undefined
    ) {

        suggestion.textContent =
            `${formatSmartPriceINR(data.suggested_min_rate)} – ` +
            `${formatSmartPriceINR(data.suggested_max_rate)} per night`;

    } else {

        suggestion.textContent =
            "Not available yet. At least 3 same-type comparable " +
            "properties are required.";

    }


    // Pricing explanation

    document.querySelector(
        "#smartprice-explanation"
    ).textContent = data.explanation || "No explanation available.";


    // Comparable property table

    const tableBody = document.querySelector(
        "#smartprice-comparables-body"
    );

    tableBody.replaceChildren();

    if (!data.comparables || data.comparables.length === 0) {

        const row = document.createElement("tr");
        const cell = document.createElement("td");

        cell.colSpan = 6;
        cell.textContent = "No comparable properties found.";

        row.appendChild(cell);
        tableBody.appendChild(row);

    } else {

        data.comparables.forEach(function(property) {

            const row = document.createElement("tr");

            const values = [
                property.property_name,
                property.city,
                property.property_type,
                property.max_guests,
                property.bedrooms,
                formatSmartPriceINR(property.nightly_rate)
            ];

            values.forEach(function(value) {

                const cell = document.createElement("td");

                cell.textContent = value ?? "Not available";

                row.appendChild(cell);

            });

            tableBody.appendChild(row);

        });

    }


    // Limitations

    const limitationsList = document.querySelector(
        "#smartprice-limitations"
    );

    limitationsList.replaceChildren();

    (data.limitations || []).forEach(function(limitation) {

        const item = document.createElement("li");

        item.textContent = limitation;

        limitationsList.appendChild(item);

    });


    // Display results

    smartPriceResultPanel.hidden = false;

}


// ANALYZE BUTTON

if (smartPriceButton) {

    smartPriceButton.addEventListener(
        "click",
        async function() {

            const propertySlug = smartPricePropertySelect.value;

            if (!propertySlug) {

                smartPriceMessage.textContent =
                    "Please select a property first.";

                smartPriceResultPanel.hidden = true;

                return;

            }


            smartPriceButton.disabled = true;

            smartPriceButton.textContent = "Analyzing...";

            smartPriceMessage.textContent =
                "Comparing your property with approved listings...";


            try {

                const result = await apiRequest(
                    "/host/smartprice",
                    {
                        method: "POST",

                        body: JSON.stringify({
                            property_slug: propertySlug
                        })
                    }
                );


                renderSmartPriceResults(result);

                smartPriceMessage.textContent =
                    "Pricing analysis completed. Your property price has not been changed.";

            } catch(error) {

                smartPriceResultPanel.hidden = true;

                smartPriceMessage.textContent =
                    `SmartPrice analysis failed: ${error.message}`;

            } finally {

                smartPriceButton.disabled = false;

                smartPriceButton.textContent =
                    "Analyze nightly price";

            }

        }
    );

}


// CLEAR OLD RESULTS WHEN PROPERTY CHANGES

if (smartPricePropertySelect) {

    smartPricePropertySelect.addEventListener(
        "change",
        function() {

            smartPriceResultPanel.hidden = true;

            smartPriceMessage.textContent = "";

        }
    );

}
