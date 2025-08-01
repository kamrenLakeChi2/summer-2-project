const products = [
    {
      name: "Street King Hoodie",
      price: 65,
      description: "Premium streetwear hoodie made with 100% recycled cotton.",
      image: "images/hoodie.jpg"
    },
    {
      name: "Urban Legend Tee",
      price: 30,
      description: "Soft, durable t-shirt inspired by Englewood’s street art.",
      image: "images/tshirt.jpg"
    },
    {
      name: "Graffiti Snapback",
      price: 25,
      description: "Classic street snapback with Pryde graffiti logo.",
      image: "images/snapback.jpg"
    }
  ];


  const productIndex = localStorage.getItem('selectedProduct');
    const product = products[productIndex];

    const details = document.getElementById('productDetails');
    details.innerHTML = `
      <img src="${product.image}" alt="${product.name}" class="detail-image">
      <div class="detail-info">
        <h1>${product.name}</h1>
        <p class="price">$${product.price}</p>
        <p>${product.description}</p>
        <button class="add-to-cart">Add to Cart</button>
        <a href="/shop" class="back-link"> Back to Shop</a>
      </div>
    `;