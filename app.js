
console.log("LocalStay JavaScript loaded.");

// ========================================
// 1. CONNECT TO THE BACKEND
// ========================================

const API_URL = "http://127.0.0.1:8000/api/properties";

// ========================================
// 2. SELECT HTML ELEMENTS
// ========================================

const searchForm = document.querySelector("#stay-search-form");

const destinationInput = document.querySelector("#destination");
const checkInInput = document.querySelector("#check-in");
const checkOutInput = document.querySelector("#check-out");

const guestsInput = document.querySelector("#guests");
const maxPriceInput = document.querySelector("#max-price");

const sortInput = document.querySelector("#sort-by");

const propertyGrid = document.querySelector(".property-grid");
const heading = document.querySelector(".section-heading h2");

// This array stores the properties returned by FastAPI.
let currentProperties = [];


// ========================================
// 3. FORMAT PROPERTY PRICES
// ========================================

function formatPrice(price) {

    return new Intl.NumberFormat("en-IN", {
        style: "currency",
        currency: "INR",
        maximumFractionDigits: 0
    }).format(Number(price));

}


// ========================================
// 4. DISPLAY MESSAGES IN THE PROPERTY GRID
// ========================================

function showGridMessage(message) {

    propertyGrid.replaceChildren();

    const messageElement = document.createElement("p");

    messageElement.className = "property-grid-message";

    messageElement.textContent = message;

    propertyGrid.appendChild(messageElement);

}


// ========================================
// 5. CREATE IMAGE PLACEHOLDER
// ========================================

function createImagePlaceholder() {

    const placeholder = document.createElement("div");

    placeholder.className = "property-image-placeholder";

    placeholder.textContent = "Photo coming soon";

    placeholder.setAttribute("role", "img");
    placeholder.setAttribute("aria-label", "Property photo not available");

    return placeholder;

}


// ========================================
// 6. CREATE ONE PROPERTY CARD
// ========================================

function createPropertyCard(property) {

    // Create the main article.
    const card = document.createElement("article");

    card.className = "property-card";

    // ------------------------------------
    // IMAGE
    // ------------------------------------

    if (property.image_url) {

        const image = document.createElement("img");

        image.src = property.image_url;

        image.alt = property.name;

        // If an image URL is broken, show the placeholder.
        image.addEventListener("error", function () {

            image.replaceWith(createImagePlaceholder());

        });

        card.appendChild(image);

    } else {

        card.appendChild(createImagePlaceholder());

    }

    // ------------------------------------
    // PROPERTY INFORMATION CONTAINER
    // ------------------------------------

    const info = document.createElement("div");

    info.className = "property-info";


    // Property location.
    const location = document.createElement("p");

    location.className = "property-location";

    const locality = property.locality || "";
    const city = property.city || "";
    const state = property.state || "";

    if (locality && locality.toLowerCase() !== city.toLowerCase()) {

        location.textContent = `${locality}, ${city}`;

    } else {

        location.textContent = `${city}, ${state}`;

    }


    // Property name.
    const name = document.createElement("h3");

    name.textContent = property.name;


    // Property category.
    const type = document.createElement("p");

    type.className = "property-type";

    type.textContent = property.property_type;


    // Guest capacity.
    const capacity = document.createElement("p");

    capacity.className = "property-capacity";

    capacity.textContent =
        `Up to ${property.max_guests} guests`;


    // ------------------------------------
    // PRICE AND VIEW DETAILS
    // ------------------------------------

    const bottom = document.createElement("div");

    bottom.className = "property-bottom";


    // Property price.
    const price = document.createElement("p");

    price.className = "property-price";

    const priceAmount = document.createElement("strong");

    priceAmount.textContent = formatPrice(property.price_per_night);

    price.appendChild(priceAmount);

    price.appendChild(document.createTextNode(" / night"));


    // View details link.
    const detailsLink = document.createElement("a");

    detailsLink.className = "view-details";

    detailsLink.href =
        `property.html?id=${encodeURIComponent(property.slug)}`;

    detailsLink.textContent = "View details";


    // ------------------------------------
    // ASSEMBLE THE PROPERTY CARD
    // ------------------------------------

    bottom.appendChild(price);

    bottom.appendChild(detailsLink);

    info.appendChild(location);
    info.appendChild(name);
    info.appendChild(type);
    info.appendChild(capacity);
    info.appendChild(bottom);

    card.appendChild(info);

    return card;

}


// ========================================
// 7. SORT PROPERTIES
// ========================================

function sortProperties(properties) {

    const sortedProperties = [...properties];

    const sortOption = sortInput.value;

    // Lowest price first.
    if (sortOption === "price-low-high") {

        sortedProperties.sort(function (a, b) {

            return Number(a.price_per_night) -
                   Number(b.price_per_night);

        });

    }

    // Highest price first.
    else if (sortOption === "price-high-low") {

        sortedProperties.sort(function (a, b) {

            return Number(b.price_per_night) -
                   Number(a.price_per_night);

        });

    }

    // Recommended currently keeps the API's default order.
    return sortedProperties;

}


// ========================================
// 8. DISPLAY ALL PROPERTY CARDS
// ========================================

function renderProperties(properties) {

    propertyGrid.replaceChildren();

    if (properties.length === 0) {

        showGridMessage(
            "No stays match your search. Try changing your filters."
        );

        return;

    }

    const sortedProperties = sortProperties(properties);

    sortedProperties.forEach(function (property) {

        const card = createPropertyCard(property);

        propertyGrid.appendChild(card);

    });

    console.log("Properties displayed:", properties.length);

}


// ========================================
// 9. FETCH PROPERTIES FROM FASTAPI
// ========================================

async function loadProperties(params = new URLSearchParams()) {

    showGridMessage("Finding thoughtful stays for you...");

    try {

        // Build the API URL with optional search parameters.
        const url = params.toString()
            ? `${API_URL}?${params.toString()}`
            : API_URL;

        // Send a GET request to FastAPI.
        const response = await fetch(url);

        // Check whether the server returned a successful response.
        if (!response.ok) {

            throw new Error(
                `Server error: ${response.status}`
            );

        }

        // Convert the JSON response into JavaScript data.
        const properties = await response.json();

        // Save the returned properties.
        currentProperties = properties;

        // Display the property cards.
        renderProperties(currentProperties);

        return properties;

    } catch (error) {

        console.error("Unable to load properties:", error);

        currentProperties = [];

        showGridMessage(
            "Unable to load stays. Please check your backend server."
        );

        return null;

    }

}


// ========================================
// 10. HANDLE PROPERTY SEARCH
// ========================================

if (searchForm && propertyGrid) {

    searchForm.addEventListener("submit", async function (event) {

        event.preventDefault();

        // --------------------------------
        // DATE VALIDATION
        // --------------------------------

        const checkIn = checkInInput?.value || "";

        const checkOut = checkOutInput?.value || "";

        // Both dates must be selected together.
        if ((checkIn && !checkOut) || (!checkIn && checkOut)) {

            alert("Please select both check-in and check-out dates.");

            return;

        }

        // Checkout must be after check-in.
        if (checkIn && checkOut && checkOut <= checkIn) {

            alert("Check-out must be after check-in.");

            return;

        }


        // --------------------------------
        // READ SEARCH FILTERS
        // --------------------------------

        const destination = destinationInput.value.trim();

        const requestedGuests = Number(guestsInput.value);

        const requestedMaxPrice = Number(maxPriceInput.value);


        // URLSearchParams builds the API query string safely.
        const params = new URLSearchParams();


        if (destination !== "") {

            params.set("destination", destination);

        }

        if (requestedGuests > 0) {

            params.set("guests", requestedGuests);

        }

        // Zero means any budget.
        if (requestedMaxPrice > 0) {

            params.set("max_price", requestedMaxPrice);

        }


        // --------------------------------
        // UPDATE SECTION HEADING
        // --------------------------------

        if (destination === "") {

            heading.textContent = "Stays worth staying for.";

        } else {

            heading.textContent = `Stays matching "${destination}"`;

        }


        // --------------------------------
        // FETCH FILTERED PROPERTIES
        // --------------------------------

        await loadProperties(params);

        if (currentProperties.length === 0 && heading) {

            heading.textContent =
                destination
                    ? `No stays found for "${destination}"`
                    : "No stays match your filters.";

        }

    });

}


// ========================================
// 11. HANDLE SORTING
// ========================================

if (sortInput) {

    sortInput.addEventListener("change", function () {

        renderProperties(currentProperties);

    });

}


// ========================================
// 12. LOAD PROPERTIES WHEN PAGE OPENS
// ========================================

loadProperties();
