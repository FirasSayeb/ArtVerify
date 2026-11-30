import 'package:flutter/material.dart';
import 'package:front/app_localizations.dart';
import 'package:front/predict.dart';
import 'package:http/http.dart';
import 'package:lottie/lottie.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'main.dart';
import 'signup.dart';

class Home extends StatefulWidget {
  const Home({super.key});

  @override
  State<Home> createState() => _HomeState();
}

class _HomeState extends State<Home> {
  String dropdownvalue = "en";
  final _formKey = GlobalKey<FormState>();
  
bool _obscurePassword = true;
  final emailController = TextEditingController();
  final passwordController = TextEditingController();

  final List<String> items = ["en", "fr"];

  @override
  void dispose() {
    emailController.dispose();
    passwordController.dispose();
    super.dispose();
  }
  Future<void> saveData(String email) async {
  final SharedPreferences prefs = await SharedPreferences.getInstance();
  
  await prefs.setString('email', email);

}

  @override
  Widget build(BuildContext context) {
    final local = AppLocalizations.of(context)!;

    return Scaffold(
      backgroundColor: const Color(0xFFF8F9FD),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.symmetric(horizontal: 25),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.center,
            children: [

              const SizedBox(height: 20),

              // Language dropdown
              Align(
                alignment: Alignment.centerRight,
                child: DropdownButton<String>(
                  value: dropdownvalue,
                  icon: const Icon(Icons.keyboard_arrow_down),
                  underline: const SizedBox(),
                  items: items.map((String item) {
                    return DropdownMenuItem<String>(
                      value: item,
                      child: Text(item.toUpperCase()),
                    );
                  }).toList(),
                  onChanged: (String? newValue) {
                    if (newValue != null) {
                      setState(() {
                        dropdownvalue = newValue;
                      });

                      MyApp.of(context)!
                          .setLocale(Locale(newValue));
                    }
                  },
                ),
              ),

              const SizedBox(height: 15),

              // Lottie animation
              Lottie.asset(
                'assets/animations/Home.json',
                height: 200,
                fit: BoxFit.contain,
              ),

              const SizedBox(height: 10),

              // Welcome message
              Text(
                local.translate('hello'),
                style: const TextStyle(
                  fontSize: 30,
                  fontWeight: FontWeight.bold,
                  color: Color(0xFF252B48),
                ),
              ),

              const SizedBox(height: 10),

              Text(
                local.translate('welcome'),
                style: const TextStyle(
                  fontSize: 16,
                  color: Colors.grey,
                ),
                textAlign: TextAlign.center,
              ),

              const SizedBox(height: 35),

             
Form(
  key: _formKey,
  child: Column(
    children: [
      // EMAIL
      TextFormField(
         controller: emailController,
        keyboardType: TextInputType.emailAddress,
        autovalidateMode: AutovalidateMode.onUserInteraction,
        decoration: InputDecoration(
          labelText: local.translate('email'),
          prefixIcon: const Icon(Icons.email_outlined),
          border: OutlineInputBorder(
            borderRadius: BorderRadius.circular(12),
          ),
          filled: true,
          fillColor: Colors.white,
        ),
        validator: (value) {
          if (value == null || value.trim().isEmpty) {
            return local.translate('email_required');
          }

          final emailRegex = RegExp(
            r'^[\w.+-]+@[\w-]+(\.[\w-]+)+$',
          );

          if (!emailRegex.hasMatch(value.trim())) {
            return local.translate('email_invalid');
          }

          return null;
        },
      ),

      const SizedBox(height: 20),

      // PASSWORD
      TextFormField(
        controller: passwordController,
        obscureText: _obscurePassword,
        autovalidateMode: AutovalidateMode.onUserInteraction,
        decoration: InputDecoration(
          labelText: local.translate('password'),
          prefixIcon: const Icon(Icons.lock_outline),
          suffixIcon: IconButton(
            icon: Icon(
              _obscurePassword
                  ? Icons.visibility_off
                  : Icons.visibility,
            ),
            tooltip: local.translate(
              _obscurePassword ? 'show_password' : 'hide_password',
            ),
            onPressed: () {
              setState(() {
                _obscurePassword = !_obscurePassword;
              });
            },
          ),
          border: OutlineInputBorder(
            borderRadius: BorderRadius.circular(12),
          ),
          filled: true,
          fillColor: Colors.white,
        ),
        validator: (value) {
          if (value == null || value.isEmpty) {
            return local.translate('password_required');
          }

          if (value.length < 8) {
            return local.translate('password_short');
          }

          return null;
        },
      ),
    ],
  ),
),


              const SizedBox(height: 25),

              // Login button
              SizedBox(
                width: double.infinity,
                height: 52,
                child: ElevatedButton(
                  onPressed: ()async {
                    if (_formKey.currentState!.validate()) {
  try {
    final response = await post(
      Uri.parse("http://10.0.2.2:5000/login"),
      body: {
        "email": emailController.text.trim(),
        "password": passwordController.text,
      },
    );

    if (response.statusCode == 200) {
      saveData(emailController.text);
      Navigator.push(context, MaterialPageRoute(builder: (context) => Predict()));
    } else {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(local.translate('login_error')),
        ),
      );
    }
  } catch (e) {
    print("Connection error: $e");

    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(
        content: Text("Cannot connect to the server"),
      ),
    );
  }
}

                    
                  },
                  style: ElevatedButton.styleFrom(
                    backgroundColor: const Color(0xFF635BDB),
                    foregroundColor: Colors.white,
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(12),
                    ),
                  ),
                  child: Text(
                    local.translate('login'),
                    style: const TextStyle(
                      fontSize: 17,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                ),
              ),

              const SizedBox(height: 20),

              // Signup link
              Row(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Text(local.translate('no_account')),
                  TextButton(
                    onPressed: () {
                      Navigator.push(
                        context,
                        MaterialPageRoute(
                          builder: (context) => const SignupPage(),
                        ),
                      );
                    },
                    child: Text(
                      local.translate('signup'),
                      style: const TextStyle(
                        fontWeight: FontWeight.bold,
                        color: Color(0xFF635BDB),
                      ),
                    ),
                  ),
                ],
              ),

              const SizedBox(height: 20),
            ],
          ),
        ),
      ),
    );
  }
}
