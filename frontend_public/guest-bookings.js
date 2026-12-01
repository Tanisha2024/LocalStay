
console.log("LocalStay Guest My Bookings loaded.");


// ==================================================
// 1. API CONFIGURATION
// ==================================================

const API_BASE = "http://127.0.0.1:8000/api";

let guestToken = sessionStorage.getItem(
    "localstay_guest_token"
);

let loggedInGuest = null;


// ==================================================
// 2. HTML ELEMENTS
// ==================================================

const loginPanel = document.querySelector(
    "#guest-login-panel"
);

const dashboardPanel = document.querySelector(
    "#guest-dashboard"
);

const loginForm = document.querySelector(
    "#guest-login-form"
);

const loginButton = document.querySelector(
    "#guest-login-button"
);

const loginMessage = document.querySelector(
    "#guest-login-message"
);

const logoutButton = document.querySelector(
    "#guest-logout"
);

const guestWelcomeName = document.querySelector(
    "#guest-welcome-name"
);

const guestAccountEmail = document.querySelector(
    "#guest-account-email"
);

const bookingsList = document.querySelector(
    "#guest-bookings-list"
);

const bookingCount = document.querySelector(
    "#guest-booking-count"
);

const bookingsMessage = document.querySelector(
    "#guest-bookings-message"
);


// ==================================================
// 3. API REQUEST HELPER
// ==================================================

async function apiRequest(endpoint, options = {}) {

    // Whether the request needs guest authentication.
    const {
        requiresAuth = true,
        ...fetchOptions
    } = options;

    const headers = {
        ...fetchOptions.headers
    };

    // Attach JWT for authenticated requests.
    if (requiresAuth && guestToken) {

        headers.Authorization =
            `Bearer ${guestToken}`;

    }

    // Use JSON content type for JSON request bodies.
    if (
        fetchOptions.body &&
        !(fetchOptions.body instanceof FormData)
    ) {

        headers["Content-Type"] = "application/json";

    }

    const response = await fetch(
        `${API_BASE}${endpoint}`,
        {
            ...fetchOptions,
            headers
        }
    );

    const data = await response.json().catch(
        () => null
    );

    if (!response.ok) {

        let message =
            `Request failed: ${response.status}`;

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
// 4. DISPLAY LOGIN OR DASHBOARD
// ==================================================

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


// ==================================================
// 5. GUEST LOGIN
// ==================================================

loginForm.addEventListener(
    "submit",
    async function(event) {

        event.preventDefault();

        loginButton.disabled = true;

        loginButton.textContent = "Logging in...";

        loginMessage.textContent = "";

        const email = document.querySelector(
            "#guest-login-email"
        ).value.trim().toLowerCase();

        const password = document.querySelector(
            "#guest-login-password"
        ).value;

        try {

            const result = await apiRequest(
                "/auth/login",
                {
                    method: "POST",

                    requiresAuth: false,

                    body: JSON.stringify({
                        email: email,
                        password: password
                    })
                }
            );


            // Only guest accounts can use this page.
            if (result.user.role !== "guest") {

                throw new Error(
                    "Please log in using a guest account."
                );

            }


            // Store guest access token.
            guestToken = result.access_token;

            sessionStorage.setItem(
                "localstay_guest_token",
                guestToken
            );


            // Load authenticated guest dashboard.
            await initializeGuestDashboard();

            loginForm.reset();


        } catch(error) {

            guestToken = null;

            loggedInGuest = null;

            sessionStorage.removeItem(
                "localstay_guest_token"
            );

            showLogin();

            loginMessage.textContent =
                error.message;


        } finally {

            loginButton.disabled = false;

            loginButton.textContent = "Log in";

        }

    }
);


// ==================================================
// 6. VERIFY AUTHENTICATED GUEST
// ==================================================

async function initializeGuestDashboard() {

    loggedInGuest = await apiRequest(
        "/auth/me"
    );


    // Verify account role.
    if (loggedInGuest.role !== "guest") {

        throw new Error(
            "This account does not have guest permissions."
        );

    }


    // Display guest information.
    guestWelcomeName.textContent =
        `Welcome, ${loggedInGuest.full_name}`;

    guestAccountEmail.textContent =
        loggedInGuest.email;


    showDashboard();


    // Retrieve booking history.
    await loadGuestBookings();

}


// ==================================================
// 7. LOAD GUEST BOOKINGS
// ==================================================

async function loadGuestBookings() {

    bookingsMessage.textContent = "";

    bookingsList.textContent =
        "Loading your bookings...";

    try {

        const bookings = await apiRequest(
            "/guest/bookings"
        );


        bookingCount.textContent =
            `${bookings.length} bookings`;


        renderGuestBookings(bookings);


    } catch(error) {

        bookingsList.textContent =
            "Unable to load your bookings.";

        bookingsMessage.textContent =
            error.message;


        if (
            error.message.includes("401") ||
            error.message.toLowerCase().includes(
                "invalid or expired access token"
            )
        ) {

            guestToken = null;

            loggedInGuest = null;

            sessionStorage.removeItem(
                "localstay_guest_token"
            );

            showLogin();

            loginMessage.textContent =
                "Your session has expired. Please log in again.";

        }

    }

}


// ==================================================
// 8. CURRENCY FORMATTER
// ==================================================

function formatINR(amount) {

    return new Intl.NumberFormat("en-IN", {

        style: "currency",

        currency: "INR",

        minimumFractionDigits: 2,

        maximumFractionDigits: 2

    }).format(Number(amount));

}


// ==================================================
// 9. DATE FORMATTER
// ==================================================

function formatDate(dateValue) {

    if (!dateValue) {

        return "Date unavailable";

    }

    const date = new Date(
        `${dateValue}T00:00:00`
    );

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
// 10. RENDER GUEST BOOKINGS
// ==================================================

function renderGuestBookings(bookings) {

    bookingsList.replaceChildren();


    // Empty booking history.
    if (bookings.length === 0) {

        const emptyMessage =
            document.createElement("p");

        emptyMessage.textContent =
            "You don't have any bookings yet. Explore our properties and plan your next stay.";

        bookingsList.appendChild(
            emptyMessage
        );

        return;

    }


    // Create a card for every booking.
    bookings.forEach(function(booking) {

        const card =
            document.createElement("article");

        card.className =
            "guest-booking-card";


        // Property name.
        const propertyName =
            document.createElement("h3");

        propertyName.textContent =
            booking.property_name;


        // Booking reference.
        const reference =
            document.createElement("p");

        reference.className =
            "guest-booking-reference";

        reference.textContent =
            `Booking reference: ${booking.booking_reference}`;


        // Room.
        const room =
            document.createElement("p");

        room.textContent =
            `Room: ${booking.room_name || "Room information unavailable"}`;


        // Dates.
        const dates =
            document.createElement("p");

        dates.textContent =
            `Stay: ${formatDate(booking.check_in)} – ${formatDate(booking.check_out)}`;


        // Guests and nights.
        const guests =
            document.createElement("p");

        guests.textContent =
            `${booking.guest_count} guests · ${booking.nights} nights`;


        // Price.
        const price =
            document.createElement("p");

        price.className =
            "guest-booking-price";

        price.textContent =
            formatINR(booking.total_amount);


        // Booking status.
        const status =
            document.createElement("span");

        status.className =
            `guest-booking-status ${booking.status}`;

        status.textContent =
            booking.status.toUpperCase();


        // Add booking information.
        card.append(
            propertyName,
            reference,
            room,
            dates,
            guests,
            price,
            status
        );


        // Cancellation button appears only for
        // requested or confirmed bookings.
        if (
            booking.status === "requested" ||
            booking.status === "confirmed"
        ) {

            const cancelButton =
                document.createElement("button");

            cancelButton.type = "button";

            cancelButton.className =
                "guest-cancel-button";

            cancelButton.textContent =
                "Cancel booking";

            cancelButton.addEventListener(
                "click",
                function() {

                    cancelGuestBooking(
                        booking.id,
                        cancelButton
                    );

                }
            );

            card.appendChild(
                cancelButton
            );

        }


        bookingsList.appendChild(card);

    });

}


// ==================================================
// 11. CANCEL GUEST BOOKING
// ==================================================

async function cancelGuestBooking(
    bookingId,
    button
) {

    const confirmed = window.confirm(
        "Are you sure you want to cancel this reservation?"
    );

    if (!confirmed) {

        return;

    }


    button.disabled = true;

    button.textContent = "Cancelling...";

    bookingsMessage.textContent =
        "Processing your cancellation...";


    try {

        const result = await apiRequest(
            `/guest/bookings/${bookingId}/cancel`,
            {
                method: "POST"
            }
        );


        // Refresh the booking history.
        await loadGuestBookings();


        // Show success after refreshing.
        bookingsMessage.textContent =
            `Booking ${result.booking_reference} cancelled successfully.`;


    } catch(error) {

        bookingsMessage.textContent =
            error.message;

        button.disabled = false;

        button.textContent =
            "Cancel booking";

    }

}


// ==================================================
// 12. GUEST LOGOUT
// ==================================================

logoutButton.addEventListener(
    "click",
    function() {

        sessionStorage.removeItem(
            "localstay_guest_token"
        );

        guestToken = null;

        loggedInGuest = null;

        showLogin();

        loginMessage.textContent =
            "You have logged out successfully.";

    }
);


// ==================================================
// 13. INITIALIZE GUEST BOOKINGS PAGE
// ==================================================

async function startGuestBookings() {

    // No saved token means show login.
    if (!guestToken) {

        showLogin();

        return;

    }


    try {

        await initializeGuestDashboard();

    } catch(error) {

        sessionStorage.removeItem(
            "localstay_guest_token"
        );

        guestToken = null;

        loggedInGuest = null;

        showLogin();

        loginMessage.textContent =
            "Please log in again. " + error.message;

    }

}


// START APPLICATION

startGuestBookings();
