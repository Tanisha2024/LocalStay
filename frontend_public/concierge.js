
console.log("LocalStay AI Concierge loaded.");


// ========================================
// 1. API CONFIGURATION
// ========================================

const CONCIERGE_API_URL =
    "http://127.0.0.1:8000/api/ai/concierge";


// ========================================
// 2. SELECT HTML ELEMENTS
// ========================================

const conciergeForm =
    document.querySelector("#concierge-form");

const conciergeQuestion =
    document.querySelector("#concierge-question");

const conciergeMessages =
    document.querySelector("#concierge-messages");

const conciergeSubmit =
    document.querySelector("#concierge-submit");

const conciergeStatus =
    document.querySelector("#concierge-status");
// ========================================
// CONVERSATION MEMORY
// ========================================

const CONCIERGE_HISTORY_KEY =
    "localstay_concierge_history";

const MAX_CONCIERGE_HISTORY_MESSAGES = 10;

let conciergeHistory = [];


// Restore previous messages from this browser tab.
try {

    const savedHistory = sessionStorage.getItem(
        CONCIERGE_HISTORY_KEY
    );

    if (savedHistory) {

        const parsedHistory = JSON.parse(savedHistory);

        if (Array.isArray(parsedHistory)) {

            conciergeHistory = parsedHistory
                .filter(message =>
                    ["user", "assistant"].includes(message.role) &&
                    typeof message.content === "string"
                )
                .slice(-MAX_CONCIERGE_HISTORY_MESSAGES);

        }

    }

} catch (error) {

    console.warn("Unable to restore Concierge history:", error);

}

// ========================================
// 3. SCROLL TO THE LATEST MESSAGE
// ========================================

function scrollToLatestMessage() {

    conciergeMessages.scrollTop =
        conciergeMessages.scrollHeight;

}


// ========================================
// 4. CREATE A CHAT MESSAGE
// ========================================

function createConciergeMessage(
    role,
    message,
    sources = [],
    isLoading = false
) {

    // Create the message container.
    const messageElement =
        document.createElement("article");

    messageElement.className =
        role === "user"
            ? "concierge-message user-message"
            : "concierge-message assistant-message";


    // Create the avatar.
    if (role === "assistant") {

        const avatar = document.createElement("div");

        avatar.className = "concierge-message-avatar";

        avatar.textContent = "✦";

        messageElement.appendChild(avatar);

    }


    // Create the content container.
    const content = document.createElement("div");

    content.className = "concierge-message-content";


    // Display the sender name.
    const sender = document.createElement("p");

    sender.className = "concierge-message-name";

    sender.textContent =
        role === "user"
            ? "You"
            : "LocalStay Concierge";

    content.appendChild(sender);


    // Display the message.
    const messageText = document.createElement("p");

    messageText.className = "concierge-message-text";

    messageText.textContent = message;

    content.appendChild(messageText);


    // Display references supplied by the API.
    if (role === "assistant" && sources.length > 0) {

        const sourcesContainer =
            document.createElement("div");

        sourcesContainer.className = "concierge-sources";


        const sourcesLabel =
            document.createElement("span");

        sourcesLabel.className =
            "concierge-sources-label";

        sourcesLabel.textContent =
            "Based on LocalStay records:";

        sourcesContainer.appendChild(sourcesLabel);


        // Avoid showing identical source labels repeatedly.
        const uniqueSources = new Set();

        sources.forEach(function (source) {

            const propertyName =
                source.property_name || "LocalStay property";

            const documentType =
                source.document_type === "room"
                    ? "Room information"
                    : "Property information";

            const sourceLabel =
                `${propertyName} · ${documentType}`;

            if (uniqueSources.has(sourceLabel)) {
                return;
            }

            uniqueSources.add(sourceLabel);

            const sourceItem =
                document.createElement("span");

            sourceItem.className =
                "concierge-source-item";

            sourceItem.textContent = sourceLabel;

            sourcesContainer.appendChild(sourceItem);

        });


        content.appendChild(sourcesContainer);

    }


    // Add content to the message.
    messageElement.appendChild(content);


    // Add the complete message to the chat.
    conciergeMessages.appendChild(messageElement);

    scrollToLatestMessage();

    // Return the element so a temporary loading message can be removed.
    return messageElement;

}
// ========================================
// SAVE CONVERSATION HISTORY
// ========================================

function saveConciergeHistory() {

    try {

        sessionStorage.setItem(
            CONCIERGE_HISTORY_KEY,
            JSON.stringify(conciergeHistory)
        );

    } catch (error) {

        console.error(
            "Unable to save Concierge history:",
            error
        );

    }

}


// ========================================
// RESTORE CONVERSATION ON PAGE LOAD
// ========================================

function restoreConciergeHistory() {

    conciergeHistory.forEach(function (message) {

        createConciergeMessage(
            message.role,
            message.content,
            message.sources || []
        );

    });

}


// Restore previous conversation messages.
restoreConciergeHistory();

// ========================================
// 5. HANDLE CHAT SUBMISSION
// ========================================

if (conciergeForm) {

    conciergeForm.addEventListener(
        "submit",
        async function (event) {

            event.preventDefault();


            // Read the guest's question.
            const question =
                conciergeQuestion.value.trim();


            if (!question) {
                return;
            }


            // Display the guest's message.
            createConciergeMessage(
                "user",
                question
            );


            // Clear the input field.
            conciergeQuestion.value = "";


            // Prevent multiple requests at the same time.
            conciergeSubmit.disabled = true;

            conciergeSubmit.textContent = "Sending...";

            conciergeStatus.textContent =
                "Searching LocalStay information...";


            // Show a temporary loading message.
            const loadingMessage =
                createConciergeMessage(
                    "assistant",
                    "Let me check the available information..."
                );


            try {

                // Send the question to FastAPI.
                const response = await fetch(
                    CONCIERGE_API_URL,
                    {
                        method: "POST",

                        headers: {
                            "Content-Type": "application/json"
                        },

                        body: JSON.stringify({
                            question: question,
                            history:conciergeHistory
                                .slice(-MAX_CONCIERGE_HISTORY_MESSAGES)
                                .map(function(message){
                                    return {
                                        role: message.role,
                                        content:message.content
                                    };
                                })
                        })
                    }
                );


                // Read the JSON response.
                const data = await response.json();


                // Handle unsuccessful API responses.
                if (!response.ok) {

                    let errorMessage =
                        "Unable to process your question.";

                    if (data.detail) {

                        errorMessage =
                            typeof data.detail === "string"
                                ? data.detail
                                : errorMessage;

                    }

                    throw new Error(errorMessage);

                }


                // Remove the temporary loading message.
                loadingMessage.remove();


                // ========================================
// SAVE BOTH SIDES OF THE CONVERSATION
// ========================================

// Save the guest's question.
conciergeHistory.push({

    role: "user",

    content: question

});


// Save the Concierge's answer and references.
conciergeHistory.push({

    role: "assistant",

    content: data.answer,

    sources: data.sources || []

});


// Keep only the latest 10 messages.
conciergeHistory =
    conciergeHistory.slice(-MAX_CONCIERGE_HISTORY_MESSAGES);


// Save the conversation in browser session storage.
saveConciergeHistory();


// Display the answer and its references.
createConciergeMessage(
    "assistant",
    data.answer,
    data.sources || []
);


                conciergeStatus.textContent = "";


            } catch (error) {

                console.error(
                    "Concierge request failed:",
                    error
                );


                loadingMessage.remove();


                // Display a friendly error.
                createConciergeMessage(
                    "assistant",
                    error.message ||
                    "Something went wrong. Please try again."
                );


                conciergeStatus.textContent =
                    "Please check that the LocalStay backend is running.";

            }


            // Re-enable the send button.
            conciergeSubmit.disabled = false;

            conciergeSubmit.innerHTML =
                'Send <span aria-hidden="true">➤</span>';

            conciergeQuestion.focus();

        }
    );

}

/* ========================================
   LOCALSTAY LIVE AVAILABILITY CHECKER
   ======================================== */


// ========================================
// 1. SELECT AVAILABILITY ELEMENTS
// ========================================

const availabilityForm =
    document.querySelector("#concierge-availability-form");

const availabilityProperty =
    document.querySelector("#concierge-property");

const availabilityCheckIn =
    document.querySelector("#concierge-check-in");

const availabilityCheckOut =
    document.querySelector("#concierge-check-out");

const availabilityGuests =
    document.querySelector("#concierge-guests");

const availabilityButton =
    document.querySelector("#concierge-availability-submit");

const availabilityResults =
    document.querySelector("#concierge-availability-results");


// ========================================
// 2. DATE UTILITIES
// ========================================

function getLocalToday() {

    const today = new Date();

    const year = today.getFullYear();

    const month = String(today.getMonth() + 1).padStart(2, "0");

    const day = String(today.getDate()).padStart(2, "0");

    return `${year}-${month}-${day}`;

}


// ========================================
// 3. FORMAT ROOM PRICES
// ========================================

function formatAvailabilityPrice(amount) {

    return new Intl.NumberFormat("en-IN", {

        style: "currency",

        currency: "INR",

        maximumFractionDigits: 2

    }).format(Number(amount));

}


// ========================================
// 4. DISPLAY AVAILABILITY MESSAGES
// ========================================

function showAvailabilityMessage(message) {

    availabilityResults.replaceChildren();

    const messageElement =
        document.createElement("p");

    messageElement.className =
        "availability-result-message";

    messageElement.textContent = message;

    availabilityResults.appendChild(messageElement);

}


// ========================================
// 5. LOAD APPROVED PROPERTIES
// ========================================

async function loadConciergeProperties() {

    availabilityProperty.replaceChildren();

    const loadingOption =
        document.createElement("option");

    loadingOption.value = "";

    loadingOption.textContent = "Loading properties...";

    availabilityProperty.appendChild(loadingOption);


    try {

        const response = await fetch(
            "http://127.0.0.1:8000/api/properties"
        );


        if (!response.ok) {

            throw new Error("Unable to load LocalStay properties.");

        }


        const properties = await response.json();


        availabilityProperty.replaceChildren();


        const defaultOption =
            document.createElement("option");

        defaultOption.value = "";

        defaultOption.textContent = "Select a property";

        availabilityProperty.appendChild(defaultOption);


        properties.forEach(function (property) {

            const option = document.createElement("option");

            option.value = property.slug;

            option.textContent = property.name;

            availabilityProperty.appendChild(option);

        });


        if (properties.length === 0) {

            defaultOption.textContent =
                "No approved properties available";

        }

    } catch (error) {

        console.error(
            "Unable to load Concierge properties:",
            error
        );

        availabilityProperty.replaceChildren();

        const errorOption =
            document.createElement("option");

        errorOption.value = "";

        errorOption.textContent = "Unable to load properties";

        availabilityProperty.appendChild(errorOption);

        showAvailabilityMessage(error.message);

    }

}


// ========================================
// 6. SET DATE RESTRICTIONS
// ========================================

function initializeAvailabilityDates() {

    const today = getLocalToday();

    availabilityCheckIn.min = today;


    availabilityCheckOut.min = today;


    availabilityCheckIn.addEventListener(
        "change",
        function () {

            if (!availabilityCheckIn.value) {
                return;
            }


            // Checkout must be at least one day after check-in.
            const minimumCheckout =
                new Date(
                    `${availabilityCheckIn.value}T00:00:00`
                );


            minimumCheckout.setDate(
                minimumCheckout.getDate() + 1
            );


            const year =
                minimumCheckout.getFullYear();

            const month =
                String(
                    minimumCheckout.getMonth() + 1
                ).padStart(2, "0");

            const day =
                String(
                    minimumCheckout.getDate()
                ).padStart(2, "0");


            const minimumDate =
                `${year}-${month}-${day}`;


            availabilityCheckOut.min = minimumDate;


            if (
                availabilityCheckOut.value &&
                availabilityCheckOut.value < minimumDate
            ) {

                availabilityCheckOut.value = minimumDate;

            }

        }
    );

}


// ========================================
// 7. DISPLAY AVAILABLE ROOM CARDS
// ========================================

function renderConciergeAvailability(result) {

    availabilityResults.replaceChildren();


    const heading =
        document.createElement("p");

    heading.className = "availability-result-heading";


    heading.textContent =
        `${result.available_room_count} room(s) available at ${result.property_name}`;


    availabilityResults.appendChild(heading);


    if (!result.available || !result.available_rooms.length) {

        showAvailabilityMessage(
            `No rooms are available at ${result.property_name} ` +
            `from ${result.check_in} to ${result.check_out}. ` +
            "Please try different dates."
        );

        return;

    }


    result.available_rooms.forEach(function (room) {

        const card =
            document.createElement("article");

        card.className = "availability-room-card";


        // Room name.
        const roomName =
            document.createElement("h4");

        roomName.textContent = room.room_name;


        // Room type.
        const roomType =
            document.createElement("p");

        roomType.textContent =
            `Room type: ${room.room_type}`;


        // Guest capacity.
        const capacity =
            document.createElement("p");

        capacity.textContent =
            `Capacity: Up to ${room.max_guests} guests`;


        // Nightly price.
        const price =
            document.createElement("p");

        price.className = "availability-room-price";

        price.textContent =
            `${formatAvailabilityPrice(room.nightly_rate)} / night`;


        // Additional fees.
        const cleaning =
            document.createElement("p");

        cleaning.textContent =
            `Cleaning fee: ${formatAvailabilityPrice(room.cleaning_fee)}`;


        const platform =
            document.createElement("p");

        platform.textContent =
            `Platform fee: ${formatAvailabilityPrice(room.platform_fee)}`;


        card.append(
            roomName,
            roomType,
            capacity,
            price,
            cleaning,
            platform
        );


        availabilityResults.appendChild(card);

    });

}


// ========================================
// 8. CHECK LIVE ROOM AVAILABILITY
// ========================================

if (availabilityForm) {

    availabilityForm.addEventListener(
        "submit",
        async function (event) {

            event.preventDefault();


            const slug =
                availabilityProperty.value;

            const checkIn =
                availabilityCheckIn.value;

            const checkOut =
                availabilityCheckOut.value;

            const guests =
                Number(availabilityGuests.value);


            // Validate required information.
            if (!slug || !checkIn || !checkOut) {

                showAvailabilityMessage(
                    "Please select a property and both dates."
                );

                return;

            }


            if (checkIn < getLocalToday()) {

                showAvailabilityMessage(
                    "Check-in date cannot be in the past."
                );

                return;

            }


            if (checkOut <= checkIn) {

                showAvailabilityMessage(
                    "Check-out must be after check-in."
                );

                return;

            }


            // Prepare the API parameters.
            const params = new URLSearchParams({

                check_in: checkIn,

                check_out: checkOut,

                guests: String(guests)

            });


            availabilityButton.disabled = true;

            availabilityButton.textContent =
                "Checking rooms...";


            showAvailabilityMessage(
                "Checking live booking records..."
            );


            try {

                // Call the existing FastAPI availability endpoint.
                const url =
                    `http://127.0.0.1:8000/api/properties/` +
                    `${encodeURIComponent(slug)}/availability?` +
                    params.toString();


                const response = await fetch(url);


                const result = await response.json();


                if (!response.ok) {

                    throw new Error(
                        result.detail ||
                        "Unable to check room availability."
                    );

                }


                // Display the actual database result.
                renderConciergeAvailability(result);


            } catch (error) {

                console.error(
                    "Live availability check failed:",
                    error
                );

                showAvailabilityMessage(
                    error.message ||
                    "Unable to check availability. Please try again."
                );

            } finally {

                availabilityButton.disabled = false;

                availabilityButton.textContent =
                    "Check availability";

            }

        }
    );

}


// ========================================
// 9. INITIALIZE AVAILABILITY CHECKER
// ========================================

if (
    availabilityForm &&
    availabilityProperty &&
    availabilityCheckIn &&
    availabilityCheckOut
) {

    initializeAvailabilityDates();

    loadConciergeProperties();

}
