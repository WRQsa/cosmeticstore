document.addEventListener('DOMContentLoaded', function() {
    initCartSystem();
    initQuizSystem();
    updateCartCount();
});

function initCartSystem() {
    document.addEventListener('click', function(e) {
        if (e.target.classList.contains('add-to-cart')) {
            const productId = e.target.getAttribute('data-product-id');
            const quantity = getQuantityForProduct(productId);
            addToCart(productId, quantity);
        }
        
        if (e.target.classList.contains('quantity-btn')) {
            const itemId = e.target.getAttribute('data-item-id');
            const isPlus = e.target.classList.contains('plus');
            updateCartItemQuantity(itemId, isPlus);
        }
        
        if (e.target.classList.contains('remove-btn')) {
            const itemId = e.target.closest('.cart-item').getAttribute('data-item-id');
            removeFromCart(itemId);
        }
    });
}

function addToCart(productId, quantity = 1) {
    fetch('/add_to_cart', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({product_id: parseInt(productId), quantity: parseInt(quantity)})
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showNotification(data.message);
            updateCartCount(data.cart_count);
        } else {
            showNotification('Ошибка при добавлении в корзину', 'error');
        }
    })
    .catch(error => {
        showNotification('Ошибка при добавлении в корзину', 'error');
    });
}

function getQuantityForProduct(productId) {
    const quantitySelect = document.getElementById('quantity');
    return quantitySelect ? parseInt(quantitySelect.value) : 1;
}

function updateCartItemQuantity(itemId, isPlus) {
    const quantityElement = document.querySelector(`[data-item-id="${itemId}"] .quantity`);
    let quantity = parseInt(quantityElement.textContent);
    
    quantity = isPlus ? quantity + 1 : quantity - 1;
    if (quantity < 1) quantity = 1;
    
    fetch('/update_cart', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({item_id: parseInt(itemId), quantity: quantity})
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            quantityElement.textContent = quantity;
            updateCartCountFromServer();
            setTimeout(() => window.location.reload(), 500);
        }
    })
    .catch(error => {
        showNotification('Ошибка при обновлении корзины', 'error');
    });
}

function removeFromCart(itemId) {
    if (confirm('Удалить товар из корзины?')) {
        fetch(`/remove_from_cart_ajax/${itemId}`)
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                showNotification('Товар удален из корзины');
                updateCartCount(data.cart_count);
                const itemElement = document.querySelector(`[data-item-id="${itemId}"]`);
                if (itemElement) itemElement.remove();
                setTimeout(() => window.location.reload(), 1000);
            }
        })
        .catch(error => {
            showNotification('Ошибка при удалении товара', 'error');
        });
    }
}

function updateCartCount(count) {
    const cartCountElement = document.getElementById('cart-count');
    if (cartCountElement) {
        if (count !== undefined) {
            cartCountElement.textContent = count;
            localStorage.setItem('cartCount', count);
        } else {
            const savedCount = localStorage.getItem('cartCount');
            cartCountElement.textContent = savedCount || '0';
        }
    }
}

function updateCartCountFromServer() {
    fetch('/get_cart_count')
    .then(response => response.json())
    .then(data => updateCartCount(data.cart_count))
    .catch(error => console.error('Error loading cart count:', error));
}

function showNotification(message, type = 'success') {
    const oldNotification = document.querySelector('.notification');
    if (oldNotification) oldNotification.remove();
    
    const notification = document.createElement('div');
    notification.className = `notification ${type}`;
    notification.innerHTML = `<div class="notification-content"><span class="notification-icon">${type === 'success' ? '✅' : '❌'}</span><span class="notification-text">${message}</span></div>`;
    document.body.appendChild(notification);
    
    setTimeout(() => notification.classList.add('show'), 100);
    setTimeout(() => {
        notification.classList.remove('show');
        setTimeout(() => notification.remove(), 300);
    }, 3000);
}

function initQuizSystem() {
    const steps = document.querySelectorAll('.quiz-step');
    const nextButtons = document.querySelectorAll('.next-step');
    const prevButtons = document.querySelectorAll('.prev-step');
    const options = document.querySelectorAll('.quiz-option');
    const getRecommendationsBtn = document.getElementById('get-recommendations');
    
    let currentStep = 0;
    
    nextButtons.forEach(button => {
        button.addEventListener('click', function() {
            if (currentStep < steps.length - 1) {
                steps[currentStep].classList.remove('active');
                currentStep++;
                steps[currentStep].classList.add('active');
            }
        });
    });
    
    prevButtons.forEach(button => {
        button.addEventListener('click', function() {
            if (currentStep > 0) {
                steps[currentStep].classList.remove('active');
                currentStep--;
                steps[currentStep].classList.add('active');
            }
        });
    });
    
    options.forEach(option => {
        option.addEventListener('click', function() {
            const parent = this.parentElement;
            const siblings = parent.querySelectorAll('.quiz-option');
            siblings.forEach(sibling => sibling.classList.remove('selected'));
            this.classList.add('selected');
        });
    });
    
    if (getRecommendationsBtn) {
        getRecommendationsBtn.addEventListener('click', function() {
            const quizData = {
                skin_type: document.querySelector('#step1 .quiz-option.selected')?.getAttribute('data-value'),
                skin_problems: document.querySelector('#step2 .quiz-option.selected')?.getAttribute('data-value'),
                budget: document.querySelector('#step3 .quiz-option.selected')?.getAttribute('data-value')
            };
            
            if (!quizData.skin_type || !quizData.skin_problems || !quizData.budget) {
                showNotification('Пожалуйста, ответьте на все вопросы', 'error');
                return;
            }
            
            fetch('/save_quiz', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify(quizData)
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    showNotification(`AI анализирует ваши ответы... Вы получили ${data.points} баллов!`);
                    setTimeout(() => window.location.href = '/recommendations', 1500);
                } else {
                    showNotification('Ошибка при сохранении ответов', 'error');
                }
            })
            .catch(error => showNotification('Ошибка при сохранении ответов', 'error'));
        });
    }
}

window.addPoints = function(points) {
    fetch('/add_points', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({points: points})
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            document.querySelector('.points').textContent = data.new_points;
            showNotification('Баллы добавлены!');
        }
    });
};