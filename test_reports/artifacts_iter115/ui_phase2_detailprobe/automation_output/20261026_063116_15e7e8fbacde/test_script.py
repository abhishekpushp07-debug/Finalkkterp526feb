async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_url('**/dashboard**', timeout=20000)

        data = await page.evaluate("""async () => {
            const token = localStorage.getItem('token');
            const id = 'c08aedd1-55c7-43c2-9a5c-b6638b1d922e';
            const res = await fetch(`/api/payments/${id}`, {headers: {Authorization: `Bearer ${token}`}});
            const json = await res.json();
            return {status: res.status, payment: json.payment || null};
        }""")
        print(f"detail status={data.get('status')} payment={data.get('payment')}")
    except Exception as e:
        print(f'FAIL: detail probe {str(e)}')
