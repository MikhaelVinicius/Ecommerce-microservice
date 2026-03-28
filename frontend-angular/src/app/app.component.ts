import { Component } from '@angular/core';
import { OrderService } from './order.service';

@Component({
  selector: 'app-root',
  template: `
    <h1>Produto Incrível</h1>
    <p>Preço: R$ 50,00</p>
    <button (click)="comprar()">Comprar Agora</button>
    <p>{{ mensagem }}</p>
  `
})
export class AppComponent {
  mensagem = '';

  constructor(private orderService: OrderService) {}

  comprar() {
    this.mensagem = 'Processando...';

    const pedido = {
      product_id: 'prod_123',
      quantity: 1,
      customer_email: 'cliente@teste.com'
    };

    this.orderService.createOrder(pedido).subscribe({
      next: (response) => {
        this.mensagem = `Sucesso! ID do Pedido: ${response.order_id}`;
      },
      error: (error) => {
        this.mensagem = 'Erro ao processar pedido.';
        console.error(error);
      }
    });
  }
}