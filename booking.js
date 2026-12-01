
// ========================================
// LOCALSTAY GUEST BOOKING SYSTEM
// ========================================

console.log("LocalStay Guest Booking loaded.");


// ========================================
// 1. API CONFIGURATION
// ========================================

const API_BASE = "http://127.0.0.1:8000/api";

let availableRooms = [];

let selectedRoom = null;

let currentSearch = null;


// ========================================
// 2. SELECT HTML ELEMENTS
// ========================================

const propertySelect = document.querySelector("#property-select");

const availabilityForm = document.querySelector("#availability-form");

const checkInInput = document.querySelector("#check-in");

const checkOutInput = document.querySelector("#check-out");

const guestCountInput = document.querySelector("#guest-count");

const searchButton = document.querySelector("#search-rooms-button");

const availabilityMessage = document.querySelector("#availability-message");

const availableRoomsSection = document.querySelector(
    "#available-rooms-section"
);

const availableRoomsList = document.querySelector(
    "#available-rooms-list"
);

const availableRoomCount = document.querySelector(
    "#available-room-count"
);

const guestDetailsSection = document.querySelector(
    "#guest-details-section"
);

const guestBookingForm = document.querySelector(
    "#guest-booking-form"
);

const bookingMessage = document.querySelector("#booking-message");

const confirmBookingButton = document.querySelector(
    "#confirm-booking-button"
);

const bookingSuccessSection = document.querySelector(
    "#booking-success-section"
);


// ========================================
// 3. API REQUEST FUNCTION
// ========================================

async function apiRequest(endpoint, options = {}) {

    const headers = {
        ...options.headers
    };

    if (options.body) {

        headers["Content-Type"] = "application/json";

    }
    const guestToken = sessionStorage.getItem(
    "localstay_guest_token"
    );

    if (guestToken) {
        headers.Authorization = `Bearer ${guestToken}`; 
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

        let message = "Something went wrong.";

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


// ========================================
// 4. DATE UTILITIES
// ========================================

// Get today's date in local YYYY-MM-DD format.

function getToday() {

    const today = new Date();

    const localDate = new Date(
        today.getTime() - today.getTimezoneOffset() * 60000
    );

    return localDate.toISOString().split("T")[0];

}


// Add days to a YYYY-MM-DD date.

function addDays(dateString, numberOfDays) {

    const date = new Date(`${dateString}T00:00:00`);

    date.setDate(date.getDate() + numberOfDays);

    const year = date.getFullYear();

    const month = String(date.getMonth() + 1).padStart(2, "0");

    const day = String(date.getDate()).padStart(2, "0");

    return `${year}-${month}-${day}`;

}


// Calculate number of nights.

function calculateNights(checkIn, checkOut) {

    const start = new Date(`${checkIn}T00:00:00`);

    const end = new Date(`${checkOut}T00:00:00`);

    return Math.round(
        (end - start) / (1000 * 60 * 60 * 24)
    );

}


// Set date restrictions.

function initializeDateFields() {

    const today = getToday();

    checkInInput.min = today;

    checkOutInput.min = addDays(today, 1);

    checkInInput.addEventListener("change", function () {

        if (!checkInInput.value) return;

        const minimumCheckout = addDays(
            checkInInput.value,
            1
        );

        checkOutInput.min = minimumCheckout;

        if (
            checkOutInput.value &&
            checkOutInput.value < minimumCheckout
        ) {

            checkOutInput.value = minimumCheckout;

        }

    });

}


// ========================================
// 5. FORMAT CURRENCY
// ========================================

function formatINR(amount) {

    return new Intl.NumberFormat("en-IN", {

        style: "currency",

        currency: "INR",

        minimumFractionDigits: 2,

        maximumFractionDigits: 2

    }).format(Number(amount));

}


// ========================================
// 6. LOAD AVAILABLE PROPERTIES
// ========================================

async function loadProperties() {

    propertySelect.replaceChildren();

    const loadingOption = document.createElement("option");

    loadingOption.value = "";

    loadingOption.textContent = "Loading properties...";

    propertySelect.appendChild(loadingOption);

    try {

        const properties = await apiRequest("/properties");

        propertySelect.replaceChildren();

        const defaultOption = document.createElement("option");

        defaultOption.value = "";

        defaultOption.textContent = "Select a property";

        propertySelect.appendChild(defaultOption);


        properties.forEach(function (property) {

            const option = document.createElement("option");

            option.value = property.slug;

            option.textContent = property.name;

            propertySelect.appendChild(option);

        });


        if (properties.length === 0) {

            defaultOption.textContent =
                "No approved properties available";

        }

    } catch (error) {

        propertySelect.replaceChildren();

        const errorOption = document.createElement("option");

        errorOption.value = "";

        errorOption.textContent = "Unable to load properties";

        propertySelect.appendChild(errorOption);

        availabilityMessage.textContent = error.message;

    }

}


// ========================================
// 7. SEARCH AVAILABLE ROOMS
// ========================================

availabilityForm.addEventListener(
    "submit",
    async function (event) {

        event.preventDefault();

        const slug = propertySelect.value;

        const checkIn = checkInInput.value;

        const checkOut = checkOutInput.value;

        const guests = Number(guestCountInput.value);


        // Validate required values.

        if (!slug || !checkIn || !checkOut) {

            availabilityMessage.textContent =
                "Please select a property and both dates.";

            return;

        }

        if (checkOut <= checkIn) {

            availabilityMessage.textContent =
                "Check-out must be after check-in.";

            return;

        }

        if (guests < 1 || guests > 50) {

            availabilityMessage.textContent =
                "Please enter a valid guest count.";

            return;

        }


        // Reset previous selection.

        selectedRoom = null;

        availableRooms = [];

        currentSearch = null;

        guestDetailsSection.hidden = true;

        bookingSuccessSection.hidden = true;

        availableRoomsSection.hidden = true;

        availabilityMessage.textContent =
            "Checking available rooms...";

        searchButton.disabled = true;

        searchButton.textContent = "Searching...";


        try {

            // Request actual availability from FastAPI.

            const params = new URLSearchParams({

                check_in: checkIn,

                check_out: checkOut,

                guests: String(guests)

            });

            const result = await apiRequest(
                `/properties/${encodeURIComponent(slug)}/availability?${params.toString()}`
            );


            // Save the search details.

            currentSearch = {

                property_slug: slug,

                check_in: checkIn,

                check_out: checkOut,

                guests: guests,

                nights: calculateNights(checkIn, checkOut)

            };


            availableRooms = result.available_rooms || [];

            renderAvailableRooms();


            availabilityMessage.textContent =
                result.message;


        } catch (error) {

            availabilityMessage.textContent =
                error.message;

        } finally {

            searchButton.disabled = false;

            searchButton.textContent =
                "Search available rooms";

        }

    }
);


// ========================================
// 8. DISPLAY AVAILABLE ROOMS
// ========================================

function renderAvailableRooms() {

    availableRoomsList.replaceChildren();

    availableRoomsSection.hidden = false;

    availableRoomCount.textContent =
        `${availableRooms.length} available`;


    if (availableRooms.length === 0) {

        const message = document.createElement("p");

        message.textContent =
            "No rooms are available for these dates. Please try different dates.";

        availableRoomsList.appendChild(message);

        return;

    }


    availableRooms.forEach(function (room) {

        const card = document.createElement("article");

        card.className = "available-room-card";


        const heading = document.createElement("h3");

        heading.textContent = room.room_name;


        const type = document.createElement("p");

        type.textContent =
            `Room type: ${room.room_type}`;


        const capacity = document.createElement("span");

        capacity.className = "room-capacity";

        capacity.textContent =
            `Up to ${room.max_guests} guests`;


        const price = document.createElement("p");

        price.className = "available-room-price";

        price.textContent =
            `${formatINR(room.nightly_rate)} / night`;


        const cleaning = document.createElement("p");

        cleaning.textContent =
            `Cleaning fee: ${formatINR(room.cleaning_fee)}`;


        const platform = document.createElement("p");

        platform.textContent =
            `Platform fee: ${formatINR(room.platform_fee)}`;


        const nights = document.createElement("p");

        nights.textContent =
            `${currentSearch.nights} night(s)`;


        const selectButton = document.createElement("button");

        selectButton.type = "button";

        selectButton.className = "booking-primary-button";

        selectButton.textContent = "Select this room";


        selectButton.addEventListener("click", function () {

            selectRoom(room);

        });


        card.append(

            heading,

            type,

            capacity,

            price,

            cleaning,

            platform,

            nights,

            selectButton

        );

        availableRoomsList.appendChild(card);

    });

}


// ========================================
// 9. SELECT A ROOM
// ========================================

function selectRoom(room) {

    selectedRoom = room;

    guestDetailsSection.hidden = false;

    bookingSuccessSection.hidden = true;

    bookingMessage.textContent = "";


    const summary = document.querySelector(
        "#selected-room-summary"
    );

    summary.replaceChildren();


    const heading = document.createElement("h3");

    heading.textContent = room.room_name;


    const property = document.createElement("p");

    property.textContent =
        `Property: ${propertySelect.options[propertySelect.selectedIndex].textContent}`;


    const dates = document.createElement("p");

    dates.textContent =
        `${currentSearch.check_in} to ${currentSearch.check_out}`;


    const guestInfo = document.createElement("p");

    guestInfo.textContent =
        `${currentSearch.guests} guests | ${currentSearch.nights} nights`;


    summary.append(
        heading,
        property,
        dates,
        guestInfo
    );


    // Calculate estimated TruePrice.

    calculateTruePrice(room);


    // Show guest form.

    guestDetailsSection.scrollIntoView({

        behavior: "smooth",

        block: "start"

    });

}


// ========================================
// 10. CALCULATE TRUEPRICE
// ========================================

function calculateTruePrice(room) {

    const nights = currentSearch.nights;


    const accommodation =

        Number(room.nightly_rate) * nights;


    const cleaning = Number(room.cleaning_fee);


    const platform = Number(room.platform_fee);


    const total =

        accommodation + cleaning + platform;


    // Display each price component.

    document.querySelector(
        "#price-accommodation"
    ).textContent = formatINR(accommodation);


    document.querySelector(
        "#price-cleaning"
    ).textContent = formatINR(cleaning);


    document.querySelector(
        "#price-platform"
    ).textContent = formatINR(platform);


    document.querySelector(
        "#price-total"
    ).textContent = formatINR(total);


    document.querySelector(
        "#price-nights"
    ).textContent =
        `${formatINR(room.nightly_rate)} × ${nights} nights. Final price will be calculated again by the server.`;

}


// ========================================
// 11. SUBMIT BOOKING REQUEST
// ========================================

guestBookingForm.addEventListener(
    "submit",
    async function (event) {

        event.preventDefault();


        if (!selectedRoom || !currentSearch) {

            bookingMessage.textContent =
                "Please select an available room first.";

            return;

        }


        confirmBookingButton.disabled = true;

        confirmBookingButton.textContent =
            "Submitting request...";

        bookingMessage.textContent =
            "Creating your booking request...";


        const bookingData = {

            property_slug: currentSearch.property_slug,

            room_id: selectedRoom.room_id,

            guest_name: document.querySelector(
                "#guest-name"
            ).value.trim(),

            guest_email: document.querySelector(
                "#guest-email"
            ).value.trim(),

            check_in: currentSearch.check_in,

            check_out: currentSearch.check_out,

            guest_count: currentSearch.guests

        };


        try {

            // Send booking to FastAPI.

            const result = await apiRequest(
                "/bookings",
                {

                    method: "POST",

                    body: JSON.stringify(bookingData)

                }
            );


            // Display success only after the server confirms saving.

            showBookingSuccess(result);


        } catch (error) {

            bookingMessage.textContent =
                error.message;

        } finally {

            confirmBookingButton.disabled = false;

            confirmBookingButton.textContent =
                "Submit booking request";

        }

    }
);


// ========================================
// 12. SHOW BOOKING CONFIRMATION
// ========================================

function showBookingSuccess(booking) {

    const details = document.querySelector(
        "#booking-confirmation-details"
    );

    details.replaceChildren();


    const confirmationItems = [

        `Booking reference: ${booking.booking_reference}`,

        `Room: ${selectedRoom.room_name}`,

        `Check-in: ${booking.check_in}`,

        `Check-out: ${booking.check_out}`,

        `Nights: ${booking.nights}`,

        `Total amount: ${formatINR(booking.total_amount)}`,

        `Status: ${booking.status.toUpperCase()}`

    ];


    confirmationItems.forEach(function (item) {

        const paragraph = document.createElement("p");

        paragraph.textContent = item;

        details.appendChild(paragraph);

    });


    availableRoomsSection.hidden = true;

    guestDetailsSection.hidden = true;

    bookingSuccessSection.hidden = false;


    bookingSuccessSection.scrollIntoView({

        behavior: "smooth",

        block: "start"

    });

}


// ========================================
// 13. START A NEW BOOKING SEARCH
// ========================================

document.querySelector(
    "#new-booking-button"
).addEventListener("click", function () {

    selectedRoom = null;

    currentSearch = null;

    availableRooms = [];

    guestBookingForm.reset();

    bookingSuccessSection.hidden = true;

    guestDetailsSection.hidden = true;

    availableRoomsSection.hidden = true;

    availabilityMessage.textContent = "";

    window.scrollTo({

        top: 0,

        behavior: "smooth"

    });

});


// ========================================
// 14. INITIALIZE GUEST BOOKING PAGE
// ========================================

async function initializeBookingPage() {

    initializeDateFields();

    await loadProperties();

}

initializeBookingPage();
