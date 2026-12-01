
// =============================================
// LOCALSTAY AI STAY COMPARISON
// =============================================

const COMPARISON_API = "http://127.0.0.1:8000";


// =============================================
// 1. GET HTML ELEMENTS
// =============================================

const comparisonForm = document.getElementById("comparison-form");

const propertyOptions = document.getElementById(
    "comparison-property-options"
);

const selectionCount = document.getElementById(
    "comparison-selection-count"
);

const preferencesInput = document.getElementById(
    "comparison-preferences-input"
);

const comparisonSubmit = document.getElementById(
    "comparison-submit"
);

const comparisonMessage = document.getElementById(
    "comparison-message"
);

const comparisonResults = document.getElementById(
    "comparison-results"
);

const comparisonSummary = document.getElementById(
    "comparison-results-summary"
);

const comparisonAnalysis = document.getElementById(
    "comparison-ai-analysis"
);

const comparisonPropertyGrid = document.getElementById(
    "comparison-property-grid"
);


// Store the properties loaded from the backend.
let availableComparisonProperties = [];


// =============================================
// 2. FORMAT CURRENCY
// =============================================

function formatComparisonPrice(value) {

    if (value === null || value === undefined || value === "") {
        return "Not provided";
    }

    const amount = Number(value);

    if (!Number.isFinite(amount)) {
        return String(value);
    }

    return new Intl.NumberFormat("en-IN", {
        style: "currency",
        currency: "INR",
        maximumFractionDigits: 2
    }).format(amount);
}


// =============================================
// 3. CREATE SAFE TEXT ELEMENTS
// =============================================

function createComparisonElement(tag, className, text) {

    const element = document.createElement(tag);

    if (className) {
        element.className = className;
    }

    if (text !== undefined && text !== null) {
        element.textContent = String(text);
    }

    return element;
}


// =============================================
// 4. GET PROPERTY LIST FROM API RESPONSE
// =============================================

function extractComparisonProperties(data) {

    if (Array.isArray(data)) {
        return data;
    }

    if (Array.isArray(data.properties)) {
        return data.properties;
    }

    if (Array.isArray(data.items)) {
        return data.items;
    }

    if (Array.isArray(data.results)) {
        return data.results;
    }

    return [];
}


// =============================================
// 5. LOAD AVAILABLE PROPERTIES
// =============================================

async function loadComparisonProperties() {

    propertyOptions.textContent = "Loading available properties...";

    try {

        const response = await fetch(
            `${COMPARISON_API}/api/properties`
        );

        if (!response.ok) {
            throw new Error("Unable to load LocalStay properties.");
        }

        const data = await response.json();

        availableComparisonProperties =
            extractComparisonProperties(data).filter(property => {

                const isActive = property.is_active !== false;

                const isApproved =
                    !property.listing_status ||
                    property.listing_status === "approved";

                return (
                    property.slug &&
                    isActive &&
                    isApproved
                );

            });

        propertyOptions.replaceChildren();

        if (availableComparisonProperties.length < 2) {

            propertyOptions.textContent =
                "At least two approved properties are needed for comparison.";

            return;
        }

        availableComparisonProperties.forEach(property => {

            createPropertyOption(property);

        });

        updateComparisonSelection();

    } catch (error) {

        console.error("Comparison property loading failed:", error);

        propertyOptions.textContent =
            "Unable to load properties. Please refresh the page.";

    }

}


// =============================================
// 6. CREATE PROPERTY SELECTION CARD
// =============================================

function createPropertyOption(property) {

    const label = createComparisonElement(
        "label",
        "comparison-option"
    );

    const checkbox = document.createElement("input");

    checkbox.type = "checkbox";
    checkbox.name = "comparison_property";
    checkbox.value = property.slug;

    const imageURL = property.image_url;

    if (
        typeof imageURL === "string" &&
        /^https?:\/\//i.test(imageURL)
    ) {

        const image = document.createElement("img");

        image.src = imageURL;
        image.alt = property.name || "LocalStay property";
        image.loading = "lazy";

        label.appendChild(checkbox);
        label.appendChild(image);

    } else {

        label.appendChild(checkbox);

    }

    const title = createComparisonElement(
        "span",
        "comparison-option-title",
        property.name || "Unnamed property"
    );

    const location = [
        property.locality,
        property.city,
        property.state
    ].filter(Boolean).join(", ");

    const details = [];

    if (location) {
        details.push(location);
    }

    if (property.max_guests !== null &&
        property.max_guests !== undefined) {

        details.push(`Up to ${property.max_guests} guests`);

    }

    const price =
        property.price_per_night ??
        property.property_price_per_night;

    if (price !== null && price !== undefined) {
        details.push(`${formatComparisonPrice(price)} / night`);
    }

    const detailText = createComparisonElement(
        "span",
        "comparison-option-details",
        details.join(" · ")
    );

    label.appendChild(title);
    label.appendChild(detailText);

    checkbox.addEventListener("change", () => {

        const selected = getSelectedPropertySlugs();

        // The comparison supports a maximum of three properties.
        if (selected.length > 3) {

            checkbox.checked = false;

            comparisonMessage.textContent =
                "You can compare a maximum of three properties.";

        } else {

            comparisonMessage.textContent = "";

        }

        updateComparisonSelection();

    });

    propertyOptions.appendChild(label);

}


// =============================================
// 7. GET SELECTED PROPERTY SLUGS
// =============================================

function getSelectedPropertySlugs() {

    return Array.from(
        propertyOptions.querySelectorAll(
            'input[name="comparison_property"]:checked'
        )
    ).map(input => input.value);

}


// =============================================
// 8. UPDATE SELECTION COUNT
// =============================================

function updateComparisonSelection() {

    const selected = getSelectedPropertySlugs();

    selectionCount.textContent =
        `${selected.length} of 3 properties selected.`;

    comparisonSubmit.disabled = (
        selected.length < 2 ||
        selected.length > 3
    );

}


// =============================================
// 9. CREATE A FACTUAL PROPERTY DETAIL
// =============================================

function appendComparisonFact(container, label, value) {

    const row = createComparisonElement(
        "div",
        "comparison-fact"
    );

    const labelElement = createComparisonElement(
        "span",
        "",
        label
    );

    const valueElement = createComparisonElement(
        "span",
        "",
        value === null || value === undefined || value === ""
            ? "Not provided"
            : value
    );

    row.append(labelElement, valueElement);

    container.appendChild(row);

}


// =============================================
// 10. DISPLAY AMENITIES
// =============================================

function renderComparisonAmenities(container, amenities) {

    const heading = createComparisonElement(
        "h4",
        "",
        "Listed amenities"
    );

    container.appendChild(heading);

    const amenityContainer = createComparisonElement(
        "div",
        "comparison-amenities"
    );

    if (!Array.isArray(amenities) || amenities.length === 0) {

        amenityContainer.textContent =
            "No amenities listed in the supplied records.";

    } else {

        amenities.forEach(amenity => {

            const tag = createComparisonElement(
                "span",
                "",
                amenity
            );

            amenityContainer.appendChild(tag);

        });

    }

    container.appendChild(amenityContainer);

}


// =============================================
// 11. DISPLAY ACCESSIBILITY INFORMATION
// =============================================

function renderComparisonAccessibility(container, accessibility) {

    const heading = createComparisonElement(
        "h4",
        "",
        "Accessibility information"
    );

    container.appendChild(heading);

    const labels = {
        step_free_entrance: "Step-free entrance",
        lift_available: "Lift available",
        wheelchair_accessible_room: "Wheelchair-accessible room",
        accessible_bathroom: "Accessible bathroom",
        accessible_parking: "Accessible parking"
    };

    Object.entries(labels).forEach(([key, label]) => {

        const value = accessibility?.[key];

        let displayValue = "Not provided";

        if (value === true || value === "yes") {
            displayValue = "Yes";
        } else if (value === false || value === "no") {
            displayValue = "No";
        } else if (
            String(value).toLowerCase() === "unknown"
        ) {
            displayValue = "Unknown";
        } else if (value !== null && value !== undefined && value !== "") {
            displayValue = value;
        }

        appendComparisonFact(
            container,
            label,
            displayValue
        );

    });

}


// =============================================
// 12. DISPLAY ACTIVE ROOM OPTIONS
// =============================================

function renderComparisonRooms(container, rooms) {

    const roomSection = createComparisonElement(
        "div",
        "comparison-room-list"
    );

    roomSection.appendChild(
        createComparisonElement("h4", "", "Active room options")
    );

    if (!Array.isArray(rooms) || rooms.length === 0) {

        roomSection.appendChild(
            createComparisonElement(
                "p",
                "",
                "No active room details provided."
            )
        );

        container.appendChild(roomSection);

        return;
    }

    rooms.forEach(room => {

        const roomCard = createComparisonElement(
            "div",
            "comparison-room"
        );

        roomCard.appendChild(
            createComparisonElement(
                "strong",
                "",
                room.room_name || "Unnamed room"
            )
        );

        const roomDetails = [
            `Room type: ${room.room_type || "Not provided"}`,
            `Maximum guests: ${room.max_guests ?? "Not provided"}`,
            `Nightly rate: ${formatComparisonPrice(room.nightly_rate)}`,
            `Cleaning fee (listed): ${formatComparisonPrice(room.cleaning_fee)}`,
            `Platform fee (listed): ${formatComparisonPrice(room.platform_fee)}`
        ];

        roomDetails.forEach(detail => {

            roomCard.appendChild(
                createComparisonElement("div", "", detail)
            );

        });

        roomSection.appendChild(roomCard);

    });

    container.appendChild(roomSection);

}


// =============================================
// 13. CREATE PROPERTY COMPARISON CARD
// =============================================

function createComparisonPropertyCard(property) {

    const card = createComparisonElement(
        "article",
        "comparison-property-card"
    );

    // Property image

    if (
        typeof property.image_url === "string" &&
        /^https?:\/\//i.test(property.image_url)
    ) {

        const image = document.createElement("img");

        image.src = property.image_url;
        image.alt = property.name || "LocalStay property";
        image.loading = "lazy";

        card.appendChild(image);

    }

    const body = createComparisonElement(
        "div",
        "comparison-property-card-body"
    );

    // Property type

    body.appendChild(
        createComparisonElement(
            "span",
            "comparison-property-type",
            property.property_type || "Property"
        )
    );

    // Property name

    body.appendChild(
        createComparisonElement(
            "h3",
            "",
            property.name
        )
    );

    // Location

    body.appendChild(
        createComparisonElement(
            "p",
            "comparison-property-location",
            property.location || "Location not provided"
        )
    );

    // Property-level reference price

    body.appendChild(
        createComparisonElement(
            "p",
            "comparison-property-price",
            `${formatComparisonPrice(property.property_price_per_night)} / night`
        )
    );

    // Factual property details

    const facts = createComparisonElement(
        "div",
        "comparison-facts"
    );

    appendComparisonFact(facts, "Maximum guests", property.max_guests);

    appendComparisonFact(facts, "Bedrooms", property.bedrooms);

    appendComparisonFact(facts, "Bathrooms", property.bathrooms);

    appendComparisonFact(
        facts,
        "Cleaning fee (listed)",
        formatComparisonPrice(property.cleaning_fee)
    );

    appendComparisonFact(
        facts,
        "Platform fee (listed)",
        formatComparisonPrice(property.platform_fee)
    );

    appendComparisonFact(
        facts,
        "Check-in",
        property.check_in_time
    );

    appendComparisonFact(
        facts,
        "Check-out",
        property.check_out_time
    );

    appendComparisonFact(
        facts,
        "Cancellation policy label",
        property.cancellation_policy
    );

    body.appendChild(facts);

    // Amenities

    renderComparisonAmenities(
        body,
        property.amenities
    );

    // Accessibility

    renderComparisonAccessibility(
        body,
        property.accessibility
    );

    // Active rooms

    renderComparisonRooms(
        body,
        property.active_rooms
    );

    card.appendChild(body);

    return card;

}


// =============================================
// 14. DISPLAY GROQ RECOMMENDATION
// =============================================

function renderComparisonAnalysis(analysis) {

    comparisonAnalysis.replaceChildren();

    comparisonAnalysis.appendChild(
        createComparisonElement(
            "h3",
            "",
            "✦ LocalStay AI recommendation"
        )
    );

    const text = String(analysis || "No AI analysis was returned.")
        .replace(/\*\*/g, "")
        .replace(/^#{1,6}\s*/gm, "")
        .replace(/^\s*[-*]\s+/gm, "• ");

    const paragraph = createComparisonElement(
        "p",
        "",
        text
    );

    // Preserve line breaks without interpreting AI output as HTML.
    paragraph.style.whiteSpace = "pre-wrap";

    comparisonAnalysis.appendChild(paragraph);

}


// =============================================
// 15. DISPLAY COMPARISON RESULTS
// =============================================

function displayComparisonResults(data) {

    comparisonAnalysis.replaceChildren();

    comparisonPropertyGrid.replaceChildren();

    comparisonSummary.textContent =
        `${data.properties.length} properties compared using LocalStay listing records.`;

    // AI-written recommendation and trade-offs.

    renderComparisonAnalysis(data.analysis);

    // Factual cards from structured database response.
    // These facts do not come from Groq's generated text.

    data.properties.forEach(property => {

        const card = createComparisonPropertyCard(property);

        comparisonPropertyGrid.appendChild(card);

    });

    comparisonResults.hidden = false;

    comparisonResults.scrollIntoView({
        behavior: "smooth",
        block: "start"
    });

}


// =============================================
// 16. SUBMIT PROPERTY COMPARISON
// =============================================

comparisonForm.addEventListener("submit", async event => {

    event.preventDefault();

    const selectedProperties = getSelectedPropertySlugs();

    const preferences = preferencesInput.value.trim();

    if (
        selectedProperties.length < 2 ||
        selectedProperties.length > 3
    ) {

        comparisonMessage.textContent =
            "Please select two or three properties.";

        return;

    }

    // Prepare request in the format expected by FastAPI.

    const requestBody = {

        property_slugs: selectedProperties,

        preferences: preferences || null

    };

    comparisonSubmit.disabled = true;

    comparisonSubmit.textContent = "Comparing stays...";

    comparisonMessage.textContent =
        "LocalStay is comparing your selected properties.";

    comparisonResults.hidden = true;

    try {

        const response = await fetch(
            `${COMPARISON_API}/api/ai/compare`,
            {
                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify(requestBody)

            }
        );

        const data = await response.json();

        if (!response.ok) {

            throw new Error(
                data.detail || "Property comparison failed."
            );

        }

        if (
            !Array.isArray(data.properties) ||
            data.properties.length !== selectedProperties.length
        ) {

            throw new Error(
                "The comparison response did not contain all selected properties."
            );

        }

        displayComparisonResults(data);

        comparisonMessage.textContent =
            "Your property comparison is ready.";

    } catch (error) {

        console.error("Stay comparison failed:", error);

        comparisonMessage.textContent =
            error.message || "Unable to compare properties. Please try again.";

    } finally {

        comparisonSubmit.textContent = "✦ Compare selected stays";

        updateComparisonSelection();

    }

});


// =============================================
// 17. INITIALIZE COMPARISON
// =============================================

loadComparisonProperties();
