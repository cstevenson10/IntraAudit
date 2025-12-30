document.addEventListener('DOMContentLoaded', () => {
    // Initialize Stripe.js with your publishable key
    const stripe = Stripe("pk_test_51Rz1OJBmE1aKx3h48ZHoLpHs49rt9ezgGNMkwDHI9rIgLpzcc60mpA5mLlP1I0qcUFAadb0smVSd1CR8wuiyfia400cJyE4WRX"); 

    const subscribeButtons = document.querySelectorAll('.subscribe-btn');
    const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]').value;

    subscribeButtons.forEach(button => {
        button.addEventListener('click', (event) => {
            event.preventDefault(); // Prevent the link from navigating
            const stripePriceId = event.target.dataset.stripePriceId;

            // Call your backend to create the checkout session
            fetch('/stripe/create-checkout-session/', { 
                method: 'POST',
                headers: {
                    'Content-Type': 'application/x-www-form-urlencoded',
                    'X-CSRFToken': csrfToken,
                },
                body: new URLSearchParams({
                    'stripe_price_id': stripePriceId
                })
            })
            .then(response => response.json())
            .then(session => {
                console.log('Received session from server:', session); // TODO: DELETE ME --- DEBUGGING STEP: Add this line ---
                // Redirect to Stripe Checkout using the session ID
                return stripe.redirectToCheckout({ sessionId: session.id });
            })
            .then(result => {
                // If redirectToCheckout fails, display the error
                if (result.error) {
                    alert(result.error.message);
                }
            })
            .catch(error => console.error('Error:', error));
        });
    });
});