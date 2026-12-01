
console.log("LocalStay property details loaded.");

// ========================================
// 1. BACKEND API ADDRESS
// ========================================

const API_BASE_URL = "http://127.0.0.1:8000/api";

const API_URL = `${API_BASE_URL}/properties`;


// ========================================
// 2. SELECT HTML ELEMENTS
// ========================================

const propertyName = document.querySelector("#property-name");
const propertyImage = document.querySelector("#property-image");
const propertyLocation = document.querySelector("#property-location");
const propertyType = document.querySelector("#property-type");
const propertyDescription = document.querySelector("#property-description");

const propertyPrice = document.querySelector("#property-price");
const propertyCapacity = document.querySelector("#property-capacity");
const propertyRating = document.querySelector("#property-rating");

const amenitiesList = document.querySelector("#amenities-list");

const amenitiesSection = document.querySelector(".amenities-section");

// TruePrice elements
const truePriceCheckIn = document.querySelector("#trueprice-check-in");
const truePriceCheckOut = document.querySelector("#trueprice-check-out");

const truePriceNightly = document.querySelector("#trueprice-nightly");
const truePriceNights = document.querySelector("#trueprice-nights");
const truePriceSubtotal = document.querySelector("#trueprice-subtotal");
const truePriceCleaning = document.querySelector("#trueprice-cleaning");
const truePricePlatform = document.querySelector("#trueprice-platform");
const truePriceTotal = document.querySelector("#trueprice-total");

const truePriceMessage = document.querySelector("#trueprice-message");

// Availability elements
const availabilityGuests = document.querySelector("#availability-guests");
const availabilityButton = document.querySelector("#check-availability-btn");
const availabilityMessage = document.querySelector("#availability-message");
const availableRoomsContainer = document.querySelector("#available-rooms");


// ========================================
// 3. STORE CURRENT PROPERTY AND ROOM
// ========================================

let currentProperty = null;

let availableRooms = [];

let selectedRoom = null;

let isCheckingAvailability = false;


// ========================================
// 4. FORMAT PRICE IN INDIAN RUPEES
// ========================================

function formatPrice(price) {

    return new Intl.NumberFormat("en-IN", {
        style: "currency",
        currency: "INR",
        maximumFractionDigits: 0
    }).format(Number(price));

}


// ========================================
// 5. DATE HELPER FUNCTIONS
// ========================================

function getLocalDateString(date = new Date()) {

    const year = date.getFullYear();

    const month = String(date.getMonth() + 1).padStart(2, "0");

    const day = String(date.getDate()).padStart(2, "0");

    return `${year}-${month}-${day}`;

}


function getNextDate(dateString) {

    const [year, month, day] = dateString.split("-").map(Number);

    const date = new Date(year, month - 1, day);

    date.setDate(date.getDate() + 1);

    return getLocalDateString(date);

}


function dateToMilliseconds(dateString) {

    const [year, month, day] = dateString.split("-").map(Number);

    return Date.UTC(year, month - 1, day);

}


// ========================================
// 6. RESET AVAILABILITY RESULTS
// ========================================

function resetAvailability(message = "Select your dates and guests to check available rooms.") {

    availableRooms = [];

    selectedRoom = null;

    if (availableRoomsContainer) {
        availableRoomsContainer.replaceChildren();
    }

    if (availabilityMessage) {
        availabilityMessage.textContent = message;
    }

    calculateTruePrice();

    updateAvailabilityButton();

}


// ========================================
// 7. VALIDATE SELECTED DATES
// ========================================

function isValidDateRange() {

    if (!truePriceCheckIn || !truePriceCheckOut) {
        return false;
    }

    const checkIn = truePriceCheckIn.value;

    const checkOut = truePriceCheckOut.value;

    if (!checkIn || !checkOut) {
        return false;
    }

    if (checkOut <= checkIn) {
        return false;
    }

    if (checkIn < getLocalDateString()) {
        return false;
    }

    return true;

}


// ========================================
// 8. ENABLE OR DISABLE AVAILABILITY BUTTON
// ========================================

function updateAvailabilityButton() {

    if (!availabilityButton) {
        return;
    }

    availabilityButton.disabled = (
        !currentProperty ||
        !isValidDateRange() ||
        isCheckingAvailability
    );

}


// ========================================
// 9. TRUEPRICE CALCULATION
// ========================================

function calculateTruePrice() {

    if (!currentProperty) {
        return;
    }

    // Use the selected room's prices when a room is selected.
    // Otherwise, show the property's general price estimate.

    const pricingSource = selectedRoom || currentProperty;

    const nightlyPrice = Number(
        pricingSource.nightly_rate ?? currentProperty.price_per_night
    );

    const cleaningFee = Number(
        pricingSource.cleaning_fee ?? currentProperty.cleaning_fee ?? 0
    );

    const platformFee = Number(
        pricingSource.platform_fee ?? currentProperty.platform_fee ?? 0
    );

    // Display the applicable prices.

    truePriceNightly.textContent = formatPrice(nightlyPrice);

    truePriceCleaning.textContent = formatPrice(cleaningFee);

    truePricePlatform.textContent = formatPrice(platformFee);


    // Read selected dates.

    const checkIn = truePriceCheckIn.value;

    const checkOut = truePriceCheckOut.value;


    // Reset calculated amounts.

    truePriceNights.textContent = "—";

    truePriceSubtotal.textContent = "—";

    truePriceTotal.textContent = "—";


    if (!checkIn || !checkOut) {

        truePriceMessage.textContent =
            "Select both check-in and check-out dates to calculate your total stay price.";

        return;

    }


    if (checkOut <= checkIn) {

        truePriceMessage.textContent =
            "Check-out must be after check-in.";

        return;

    }


    if (checkIn < getLocalDateString()) {

        truePriceMessage.textContent =
            "Check-in date cannot be in the past.";

        return;

    }


    // Calculate number of nights.

    const startDate = dateToMilliseconds(checkIn);

    const endDate = dateToMilliseconds(checkOut);

    const numberOfNights = Math.round(
        (endDate - startDate) / (1000 * 60 * 60 * 24)
    );


    // Calculate accommodation subtotal.

    const subtotal = nightlyPrice * numberOfNights;


    // Cleaning and platform fees are charged once per stay.

    const total = (
        subtotal +
        cleaningFee +
        platformFee
    );


    // Display calculated values.

    truePriceNights.textContent = numberOfNights;

    truePriceSubtotal.textContent = formatPrice(subtotal);

    truePriceTotal.textContent = formatPrice(total);


    // Explain the estimate.

    truePriceMessage.textContent = selectedRoom
        ? `Price for ${numberOfNights} night(s) using ${selectedRoom.room_name}. Availability was checked, but the booking is not confirmed.`
        : `Estimated price for ${numberOfNights} night(s). Select Check Availability to find a room. Taxes are not included.`;

}


// ========================================
// 10. CREATE IMAGE PLACEHOLDER
// ========================================

function createImagePlaceholder() {

    const placeholder = document.createElement("div");

    placeholder.className = "details-image-placeholder";

    placeholder.textContent = "Photo coming soon";

    placeholder.setAttribute("role", "img");

    placeholder.setAttribute(
        "aria-label",
        "Property photo not available"
    );

    return placeholder;

}


// ========================================
// 11. DISPLAY PROPERTY IMAGE
// ========================================

function displayPropertyImage(imageUrl, name) {

    if (!imageUrl) {

        propertyImage.replaceWith(createImagePlaceholder());

        return;

    }

    propertyImage.src = imageUrl;

    propertyImage.alt = name;

    propertyImage.addEventListener("error", function () {

        if (propertyImage.isConnected) {
            propertyImage.replaceWith(createImagePlaceholder());
        }

    }, { once: true });

}


// ========================================
// 12. DISPLAY PROPERTY AMENITIES
// ========================================

function displayAmenities(amenities) {

    amenitiesList.replaceChildren();

    if (!amenities || amenities.length === 0) {

        const listItem = document.createElement("li");

        listItem.textContent = "No amenities listed yet.";

        amenitiesList.appendChild(listItem);

        return;

    }

    amenities.forEach(function (amenity) {

        const listItem = document.createElement("li");

        listItem.textContent = amenity.name;

        amenitiesList.appendChild(listItem);

    });

}


// ========================================
// 13. DISPLAY PROPERTY INFORMATION
// ========================================

function displayProperty(property) {

    currentProperty = property;

    propertyName.textContent = property.name;

    propertyLocation.textContent =
        `${property.locality}, ${property.city}, ${property.state}`;

    propertyType.textContent = property.property_type;

    propertyDescription.textContent = property.description;

    displayPropertyImage(property.image_url, property.name);

    propertyPrice.textContent =
        formatPrice(property.price_per_night);

    propertyCapacity.textContent =
        `${property.max_guests} guests`;

    propertyRating.textContent = "Not rated yet";

    displayAmenities(property.amenities);

    // Limit guest selection to the property's capacity.

    if (availabilityGuests) {

        availabilityGuests.max = property.max_guests;

        availabilityGuests.value = "1";

    }

    resetAvailability();

    document.title = `${property.name} | LocalStay`;

}


// ========================================
// 14. DISPLAY PROPERTY LOADING ERRORS
// ========================================

function displayError(message) {

    propertyName.textContent = "Unable to load property";

    propertyDescription.textContent = message;

    propertyLocation.textContent = "";

    propertyType.textContent = "";

    propertyImage.replaceWith(createImagePlaceholder());

    amenitiesSection.hidden = true;

    if (availabilityButton) {
        availabilityButton.disabled = true;
    }

}


// ========================================
// 15. FETCH ONE PROPERTY FROM FASTAPI
// ========================================

async function loadPropertyDetails() {

    const urlParameters = new URLSearchParams(
        window.location.search
    );

    const propertySlug = urlParameters.get("id");

    if (!propertySlug) {

        displayError(
            "No property was selected. Please return to all stays."
        );

        return;

    }

    try {

        const response = await fetch(
            `${API_URL}/${encodeURIComponent(propertySlug)}`
        );

        if (!response.ok) {

            if (response.status === 404) {

                throw new Error(
                    "This property does not exist or is unavailable."
                );

            }

            throw new Error(`Server error: ${response.status}`);

        }

        const property = await response.json();

        displayProperty(property);

        console.log("Property loaded:", property.name);

    } catch (error) {

        console.error("Unable to load property details:", error);

        displayError(
            error.message ||
            "Something went wrong while loading this property."
        );

    }

}


// ========================================
// 16. DISPLAY AVAILABLE ROOMS
// ========================================

function renderAvailableRooms() {

    availableRoomsContainer.replaceChildren();

    if (availableRooms.length === 0) {

        const message = document.createElement("p");

        message.textContent =
            "No suitable rooms are available for these dates and guest count.";

        availableRoomsContainer.appendChild(message);

        return;

    }


    availableRooms.forEach(function (room) {

        const card = document.createElement("article");

        card.className = "available-room-card";


        const isSelected = (
            selectedRoom !== null &&
            Number(selectedRoom.room_id) === Number(room.room_id)
        );

        if (isSelected) {
            card.classList.add("is-selected");
        }


        const heading = document.createElement("h3");

        heading.textContent = room.room_name;


        const type = document.createElement("p");

        type.textContent = `Room type: ${room.room_type}`;


        const capacity = document.createElement("p");

        capacity.textContent =
            `Maximum guests: ${room.max_guests}`;


        const rate = document.createElement("p");

        rate.textContent =
            `Nightly rate: ${formatPrice(room.nightly_rate)}`;


        const cleaning = document.createElement("p");

        cleaning.textContent =
            `Cleaning fee: ${formatPrice(room.cleaning_fee)}`;


        const platform = document.createElement("p");

        platform.textContent =
            `Platform fee: ${formatPrice(room.platform_fee)}`;


        const selectButton = document.createElement("button");

        selectButton.type = "button";

        selectButton.className = "select-room-btn";

        selectButton.textContent = isSelected
            ? "Selected"
            : "Select this room";

        selectButton.setAttribute(
            "aria-pressed",
            String(isSelected)
        );

        selectButton.addEventListener("click", function () {

            selectRoom(room);

        });


        card.appendChild(heading);

        card.appendChild(type);

        card.appendChild(capacity);

        card.appendChild(rate);

        card.appendChild(cleaning);

        card.appendChild(platform);

        card.appendChild(selectButton);


        // Show booking button only after room selection.

        if (isSelected) {

            const continueButton = document.createElement("button");

            continueButton.type = "button";

            continueButton.className = "continue-to-booking-btn";

            continueButton.textContent = "Continue to Booking";

            continueButton.addEventListener("click", function () {

                continueToBooking(room);

            });

            card.appendChild(continueButton);

        }


        availableRoomsContainer.appendChild(card);

    });

}


// ========================================
// 17. SELECT A ROOM
// ========================================

function selectRoom(room) {

    selectedRoom = room;

    calculateTruePrice();

    availabilityMessage.textContent =
        `${room.room_name} selected. Review your room-specific TruePrice before continuing.`;

    renderAvailableRooms();

    console.log("Selected room:", room);

}


// ========================================
// 18. CONTINUE TO BOOKING
// ========================================

function continueToBooking(room) {

    if (!currentProperty || !room) {
        return;
    }

    if (!isValidDateRange()) {

        availabilityMessage.textContent =
            "Please select valid travel dates.";

        return;

    }


    // Pass the selected property, room and dates
    // to the booking page.

    const bookingParameters = new URLSearchParams({

        property_slug: currentProperty.slug,

        room_id: String(room.room_id),

        check_in: truePriceCheckIn.value,

        check_out: truePriceCheckOut.value,

        guest_count: String(Number(availabilityGuests.value))

    });


    console.log(
        "Continuing to booking:",
        bookingParameters.toString()
    );


    window.location.href =
        `booking.html?${bookingParameters.toString()}`;

}


// ========================================
// 19. CHECK ROOM AVAILABILITY USING FASTAPI
// ========================================

async function checkAvailability() {

    if (!currentProperty) {
        return;
    }

    if (!isValidDateRange()) {

        availabilityMessage.textContent =
            "Please select valid check-in and check-out dates.";

        return;

    }


    const guestCount = Number(availabilityGuests.value);


    // Validate guest count.

    if (
        !Number.isInteger(guestCount) ||
        guestCount < 1 ||
        guestCount > currentProperty.max_guests
    ) {

        availabilityMessage.textContent =
            `Please select between 1 and ${currentProperty.max_guests} guests.`;

        return;

    }


    // Reset previous room selection.

    availableRooms = [];

    selectedRoom = null;

    availableRoomsContainer.replaceChildren();

    calculateTruePrice();


    // Prepare API parameters.

    const parameters = new URLSearchParams({

        check_in: truePriceCheckIn.value,

        check_out: truePriceCheckOut.value,

        guests: String(guestCount)

    });


    const availabilityURL =
        `${API_URL}/${encodeURIComponent(currentProperty.slug)}/availability?${parameters.toString()}`;


    try {

        isCheckingAvailability = true;

        availabilityButton.disabled = true;

        availabilityButton.textContent = "Checking...";

        availabilityMessage.textContent =
            "Checking available rooms. Please wait.";


        // Request live availability from FastAPI.

        const response = await fetch(availabilityURL);


        let result;

        try {

            result = await response.json();

        } catch {

            throw new Error("The server returned an invalid response.");

        }


        if (!response.ok) {

            const errorMessage = result.detail;

            throw new Error(
                typeof errorMessage === "string"
                    ? errorMessage
                    : `Availability check failed: ${response.status}`
            );

        }


        // Save the available room inventory.

        availableRooms = Array.isArray(result.available_rooms)
            ? result.available_rooms
            : [];


        console.log(
            "Availability response:",
            result
        );


        if (availableRooms.length === 0) {

            availabilityMessage.textContent =
                result.message ||
                "No suitable rooms are available for your selected dates.";

            calculateTruePrice();

            renderAvailableRooms();

            return;

        }


        availabilityMessage.textContent =
            `${availableRooms.length} available room(s) found for ${guestCount} guest(s). Select a room to continue.`;


        renderAvailableRooms();


    } catch (error) {

        console.error("Availability check failed:", error);

        availabilityMessage.textContent =
            error.message || "Unable to check availability. Please try again.";

    } finally {

        isCheckingAvailability = false;

        availabilityButton.textContent = "Check Availability";

        updateAvailabilityButton();

    }

}


// ========================================
// 20. SET UP TRUEPRICE DATE SELECTORS
// ========================================

function setupTruePrice() {

    if (!truePriceCheckIn || !truePriceCheckOut) {
        return;
    }


    const today = getLocalDateString();

    truePriceCheckIn.min = today;

    truePriceCheckOut.min = today;


    // Check-in date changes.

    truePriceCheckIn.addEventListener("change", function () {

        const checkIn = truePriceCheckIn.value;

        if (checkIn) {

            const earliestCheckout = getNextDate(checkIn);

            truePriceCheckOut.min = earliestCheckout;


            if (
                truePriceCheckOut.value &&
                truePriceCheckOut.value < earliestCheckout
            ) {

                truePriceCheckOut.value = "";

            }

        }


        // Old availability results are no longer valid.

        resetAvailability();

        updateAvailabilityButton();

    });


    // Check-out date changes.

    truePriceCheckOut.addEventListener("change", function () {

        resetAvailability();

        updateAvailabilityButton();

    });

}


// ========================================
// 21. SET UP AVAILABILITY CONTROLS
// ========================================

function setupAvailability() {

    if (
        !availabilityButton ||
        !availabilityMessage ||
        !availableRoomsContainer ||
        !availabilityGuests
    ) {

        console.error(
            "Availability HTML elements are missing. Check property.html."
        );

        return;

    }


    availabilityGuests.min = "1";


    availabilityGuests.addEventListener("change", function () {

        resetAvailability();

        updateAvailabilityButton();

    });


    availabilityButton.addEventListener("click", function () {

        checkAvailability();

    });


    updateAvailabilityButton();

}


// ========================================
// 22. INITIALIZE PROPERTY DETAILS PAGE
// ========================================

setupTruePrice();

setupAvailability();

loadPropertyDetails();
