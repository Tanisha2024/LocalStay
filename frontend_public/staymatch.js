// ========================================
// STAYMATCH HELPER FUNCTIONS
// ========================================

function formatPrice(price) {

    return new Intl.NumberFormat("en-IN", {
        style: "currency",
        currency: "INR",
        maximumFractionDigits: 0
    }).format(Number(price));

}


function createImagePlaceholder() {

    const placeholder = document.createElement("div");

    placeholder.className = "property-image-placeholder";

    placeholder.textContent = "Photo coming soon";

    placeholder.setAttribute("role", "img");

    placeholder.setAttribute(
        "aria-label",
        "Property photo not available"
    );

    return placeholder;

}
// ================================================
// 13. STAYMATCH AI - FRONTEND INTEGRATION
// ================================================

const STAYMATCH_API_URL =
    "http://127.0.0.1:8000/api/ai/staymatch";


// Select StayMatch HTML elements.

const stayMatchForm = document.querySelector("#staymatch-form");

const stayMatchQuery = document.querySelector("#staymatch-query");

const stayMatchCheckIn =
    document.querySelector("#staymatch-check-in");

const stayMatchCheckOut =
    document.querySelector("#staymatch-check-out");

const stayMatchGuests =
    document.querySelector("#staymatch-guests");

const stayMatchButton =
    document.querySelector("#staymatch-submit");

const stayMatchMessage =
    document.querySelector("#staymatch-message");

const stayMatchResultsSection =
    document.querySelector("#staymatch-results-section");

const stayMatchSummary =
    document.querySelector("#staymatch-summary");

const stayMatchResultsGrid =
    document.querySelector("#staymatch-results-grid");


// ================================================
// 14. DISPLAY STAYMATCH MESSAGES
// ================================================

function showStayMatchMessage(message, isError = false) {

    stayMatchMessage.textContent = message;

    stayMatchMessage.style.color = isError
        ? "#b42318"
        : "#183f35";

}


// ================================================
// 15. CREATE A STAYMATCH RESULT CARD
// ================================================

function createStayMatchCard(property, availabilityChecked) {

    const card = document.createElement("article");

    card.className = "property-card staymatch-result-card";


    // Property image.

    if (property.image_url) {

        const image = document.createElement("img");

        image.src = property.image_url;

        image.alt = property.name || "Property image";

        image.addEventListener("error", function () {

            image.replaceWith(createImagePlaceholder());

        });

        card.appendChild(image);

    } else {

        card.appendChild(createImagePlaceholder());

    }


    // Property information.

    const info = document.createElement("div");

    info.className = "property-info";


    const location = document.createElement("p");

    location.className = "property-location";

    const locationParts=[
        property.locality,
        property.city,
        property.state
    ]
    .filter(Boolean)
    .filter((value,index,array)=>
        array.findIndex(
            item=>item.toLowerCase()===value.toLowerCase()
        )===index
    );
    location.textContent=locationParts.join(",")



    const name = document.createElement("h3");

    name.textContent = property.name;


    const type = document.createElement("p");

    type.className = "property-type";

    type.textContent = property.property_type || "Property";


    info.append(location, name, type);


    // Property description.

    if (property.description) {

        const description = document.createElement("p");

        description.className = "staymatch-description";

        description.textContent = property.description;

        info.appendChild(description);

    }


    // Recommended room.

    if (property.recommended_room_name) {

        const room = document.createElement("p");

        room.className = "staymatch-room";

        room.textContent =
            `Recommended room: ${property.recommended_room_name}`;

        info.appendChild(room);

    }


    // Nightly price.

    const nightlyRate =
        property.recommended_room_nightly_rate ??
        property.min_room_nightly_rate ??
        property.base_nightly_rate;

    const bottom = document.createElement("div");

    bottom.className = "property-bottom";

    const price = document.createElement("p");

    price.className = "property-price";

    const priceStrong = document.createElement("strong");

    priceStrong.textContent = formatPrice(nightlyRate);

    price.append(priceStrong, document.createTextNode(" / night"));

    bottom.appendChild(price);

    info.appendChild(bottom);


    // Match details.

    const details = document.createElement("div");

    details.className = "staymatch-card-details";


    if (property.match_score !== null &&
        property.match_score !== undefined) {

        const score = document.createElement("p");

        score.textContent =
            `Match score: ${Number(property.match_score).toFixed(0)} / 100`;

        details.appendChild(score);

    }


    // TruePrice estimate when dates were supplied.

    
// TruePrice breakdown when travel dates are supplied.

if (
    availabilityChecked &&
    property.estimated_total_price !== null &&
    property.estimated_total_price !== undefined
) {

    const breakdown = document.createElement("div");

    breakdown.className = "staymatch-price-breakdown";


    const breakdownHeading = document.createElement("h4");

    breakdownHeading.textContent = "TruePrice breakdown";

    breakdown.appendChild(breakdownHeading);


    // Helper to create each price row safely.

    function addPriceRow(label, amount, isTotal = false) {

        if (amount === null || amount === undefined) {
            return;
        }

        const row = document.createElement("div");

        row.className = isTotal
            ? "staymatch-price-row staymatch-price-total"
            : "staymatch-price-row";


        const labelElement = document.createElement("span");

        labelElement.textContent = label;


        const amountElement = document.createElement("strong");

        amountElement.textContent = formatPrice(amount);


        row.append(labelElement, amountElement);

        breakdown.appendChild(row);

    }


    addPriceRow(
        "Accommodation subtotal",
        property.accommodation_subtotal
    );

    addPriceRow(
        "Cleaning fee",
        property.cleaning_fee
    );

    addPriceRow(
        "Platform fee",
        property.platform_fee
    );

    addPriceRow(
        "Total stay price",
        property.estimated_total_price,
        true
    );


    details.appendChild(breakdown);

}



    // Actual room availability for selected dates.

    if (availabilityChecked &&
        property.available_room_count !== null &&
        property.available_room_count !== undefined) {

        const availability = document.createElement("p");

        availability.textContent =
            `${property.available_room_count} room(s) available for your dates`;

        details.appendChild(availability);

    }


    // Reasons for the recommendation.

    if (Array.isArray(property.matching_reasons) &&
        property.matching_reasons.length > 0) {

        const reasonsHeading = document.createElement("p");

        reasonsHeading.textContent = "Why this stay matches:";

        details.appendChild(reasonsHeading);

        const reasonsList = document.createElement("ul");

        property.matching_reasons.forEach(function(reason) {

            const item = document.createElement("li");

            item.textContent = reason;

            reasonsList.appendChild(item);

        });

        details.appendChild(reasonsList);

    }


    // Matched amenities.

    if (Array.isArray(property.amenities) &&
        property.amenities.length > 0) {

        const amenities = document.createElement("p");

        amenities.textContent =
            `Amenities: ${property.amenities.join(", ")}`;

        details.appendChild(amenities);

    }


    info.appendChild(details);


    // View property details.

    const detailsLink = document.createElement("a");

    detailsLink.className = "view-details";

    detailsLink.href =
        `property.html?id=${encodeURIComponent(property.slug)}`;

    detailsLink.textContent = "View details";


    info.appendChild(detailsLink);

    card.appendChild(info);

    return card;

}


// ================================================
// 16. RENDER STAYMATCH RECOMMENDATIONS
// ================================================

function renderStayMatchResults(response) {

    const properties = Array.isArray(response.results)
        ? response.results
        : [];

    stayMatchResultsGrid.replaceChildren();

    stayMatchResultsSection.hidden = false;


    // Display the AI's interpretation of the request.

    const interpretation =
        response.interpreted_intent?.interpretation_summary;

    stayMatchSummary.textContent =
        interpretation ||
        response.message ||
        `${properties.length} matching stay(s) found.`;


    // No matching properties.

    if (properties.length === 0) {

        const emptyMessage = document.createElement("p");

        emptyMessage.className = "property-grid-message";

        emptyMessage.textContent =
            response.message ||
            "No matching stays found. Try changing your preferences.";

        stayMatchResultsGrid.appendChild(emptyMessage);

        return;

    }


    // Create a card for each recommended property.

    properties.forEach(function(property) {

        const card = createStayMatchCard(
            property,
            response.availability_checked
        );

        stayMatchResultsGrid.appendChild(card);

    });


    console.log(
        "StayMatch recommendations displayed:",
        properties.length
    );

}


// ================================================
// 17. HANDLE STAYMATCH AI SEARCH
// ================================================

if (stayMatchForm) {

    stayMatchForm.addEventListener(
        "submit",
        async function(event) {

            event.preventDefault();


            const query = stayMatchQuery.value.trim();

            const checkIn = stayMatchCheckIn.value;

            const checkOut = stayMatchCheckOut.value;

            const guests = Number(stayMatchGuests.value);


            // Validate the natural-language query.

            if (query.length < 8) {

                showStayMatchMessage(
                    "Please describe your ideal stay in at least 8 characters.",
                    true
                );

                return;

            }


            // Both dates must be provided together.

            if ((checkIn && !checkOut) ||
                (!checkIn && checkOut)) {

                showStayMatchMessage(
                    "Please select both check-in and check-out dates.",
                    true
                );

                return;

            }


            // Checkout must be after check-in.

            if (checkIn && checkOut && checkOut <= checkIn) {

                showStayMatchMessage(
                    "Check-out must be after check-in.",
                    true
                );

                return;

            }


            // Build the backend request.

            const requestData = {

                query: query,

                guests: guests,

                limit: 5

            };


            if (checkIn && checkOut) {

                requestData.check_in = checkIn;

                requestData.check_out = checkOut;

            }


            // Update the interface.

            const originalButtonText = stayMatchButton.textContent;

            stayMatchButton.disabled = true;

            stayMatchButton.textContent = "Finding your stay...";

            showStayMatchMessage(
                "Understanding your preferences and searching stays..."
            );

            stayMatchResultsSection.hidden = true;


            try {

                // Send the request to FastAPI.

                const response = await fetch(
                    STAYMATCH_API_URL,
                    {

                        method: "POST",

                        headers: {
                            "Content-Type": "application/json"
                        },

                        body: JSON.stringify(requestData)

                    }
                );


                // Read the backend response.

                const data = await response.json().catch(() => ({}));


                // Handle backend errors.

                if (!response.ok) {

                    let errorMessage =
                        `StayMatch request failed: ${response.status}`;

                    if (Array.isArray(data.detail)) {

                        errorMessage = data.detail
                            .map(error => error.msg)
                            .join(", ");

                    } else if (typeof data.detail === "string") {

                        errorMessage = data.detail;

                    }

                    throw new Error(errorMessage);

                }


                // Display real recommendations.

                renderStayMatchResults(data);

                showStayMatchMessage(
                    `${data.total_results} matching stay(s) found.`
                );


                // Bring recommendations into view.

                stayMatchResultsSection.scrollIntoView({
                    behavior: "smooth",
                    block: "start"
                });


                console.log("StayMatch API response:", data);


            } catch(error) {

                console.error("StayMatch error:", error);

                showStayMatchMessage(
                    error.message ||
                    "Unable to connect to StayMatch. Please try again.",
                    true
                );


            } finally {

                stayMatchButton.disabled = false;

                stayMatchButton.textContent = originalButtonText;

            }

        }
    );

}
