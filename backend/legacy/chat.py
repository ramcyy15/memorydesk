from ask import answer_question, supabase
from memory import extract_facts, save_facts, load_memories
from datetime import datetime, timezone


# Proceed to 6th phase

if __name__ == "__main__":
    email = "ana@brightbakery.test"
    found = supabase.table("customers").select("*").eq("email", email).execute()

    if not found.data:
        created = supabase.table("customers").insert({
            "email": email,
            "name": "Ana",
        }).execute()
        customer_id = created.data[0]["id"]
        print("New customer created.")
    else:
        customer_id = found.data[0]["id"]
        print("Existing customer found.")

    print("Customer id:", customer_id)

   
    conversation = supabase.table("conversations").insert({
        "customer_id": customer_id,
    }).execute()
    conversation_id = conversation.data[0]["id"]
    print("Conversation id:", conversation_id)

    while True:
        customer_message = input("Message: ").strip()

        if customer_message.lower() == "end":
            break               
        if not customer_message:
            continue            

        
        saved = supabase.table("messages").insert({
            "conversation_id": conversation_id,
            "role": "customer",
            "content": customer_message,
        }).execute()
        message_id = saved.data[0]["id"]

        facts = extract_facts(customer_message)
        conflicts = save_facts(customer_id, message_id, facts)

        for conflict in conflicts:
            question = (
                f"Earlier you mentioned your {conflict['key']} is "
                f"{conflict['existing_value']} [Memory #{conflict['old_id']}], "
                f"but now you said {conflict['new_value']}. "
                f"Is {conflict['new_value']} correct now? (Y/N)"
            )
            print(question)

            supabase.table("messages").insert({
                "conversation_id": conversation_id,
                "role": "agent",
                "content": question,
            }).execute()

            confirmation = input("Confirmation Y/N: ").strip()

            answer_saved = supabase.table("messages").insert({
                "conversation_id": conversation_id,
                "role": "customer",
                "content": confirmation,
            }).execute()
            confirmation_message_id = answer_saved.data[0]["id"]

            if confirmation.lower().startswith("y"):
                now = datetime.now(timezone.utc).isoformat()

                supabase.table("memories").update({
                    "status": "active",
                    "last_confirmed_at": now,
                }).eq("id", conflict["new_id"]).execute()

                supabase.table("memories").update({
                    "status": "superseded",
                    "superseded_by": conflict["new_id"],
                }).eq("id", conflict["old_id"]).execute()

                print(f"Updated: {conflict['key']} = {conflict['new_value']}")
            else:
                supabase.table("memories").update({
                    "status": "rejected",
                }).eq("id", conflict["new_id"]).execute()

                print(f"Kept: {conflict['key']} = {conflict['existing_value']}")

        load_memo = load_memories(customer_id)
        agent_message = answer_question(customer_message, load_memo)
        print(agent_message)

        supabase.table("messages").insert({
            "conversation_id": conversation_id,
            "role": "agent",
            "content": agent_message,
        }).execute()
