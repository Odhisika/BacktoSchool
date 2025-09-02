
// Wait for the DOM to be fully loaded
document.addEventListener('DOMContentLoaded', function() {
    // Example: Create a chart for product type distribution
    let productTypeData = {
        {% for type, count in count_by_type.items %}
            "{{ type }}": {{ count }},
        {% endfor %}
    };
    
    // Create a pie chart for product types
    const productTypeCtx = document.getElementById('productTypeChart').getContext('2d');
    new Chart(productTypeCtx, {
        type: 'pie',
        data: {
            labels: Object.keys(productTypeData),
            datasets: [{
                data: Object.values(productTypeData),
                backgroundColor: [
                    '#FF6384', '#36A2EB', '#FFCE56', '#4BC0C0', '#9966FF', '#FF9F40'
                ],
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            title: {
                display: true,
                text: 'Product Distribution by Type'
            }
        }
    });
    
    // Example: Add a bar chart for category distribution
    const categoryCtx = document.getElementById('categoryChart').getContext('2d');
    new Chart(categoryCtx, {
        type: 'bar',
        data: {
            labels: [{% for category in products_by_category %}"{{ category.category_name }}",{% endfor %}],
            datasets: [{
                label: 'Number of Products',
                data: [{% for category in products_by_category %}{{ category.product_count }},{% endfor %}],
                backgroundColor: '#36A2EB',
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                y: {
                    beginAtZero: true,
                    title: {
                        display: true,
                        text: 'Number of Products'
                    }
                },
                x: {
                    title: {
                        display: true,
                        text: 'Categories'
                    }
                }
            },
            title: {
                display: true,
                text: 'Products by Category'
            }
        }
    });
});